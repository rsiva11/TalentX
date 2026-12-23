"""Offline tests for Windows-friendly Ollama GGUF inference.

No Ollama service, native llama-cpp wheel or model checkpoint is needed in CI.
"""
import asyncio
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import httpx

from app.inference.contracts import InferenceUnavailable
from app.inference.execution_policy import ExecutionPolicy
from app.inference.gateway import InferenceGateway
from app.inference.model_loader import ModelLoader
from app.inference.providers.ollama_provider import APPROVED_OLLAMA_TAGS, OllamaProvider
from app.inference.providers.phi_provider import LocalCausalProvider
from benchmarks.resource_policy import InsufficientMemory, check_headroom


def settings():
    return SimpleNamespace(
        inference_runtime="ollama",
        inference_device="cpu",
        ollama_base_url="http://127.0.0.1:11434",
        inference_gguf_context_tokens=1024,
        inference_gguf_threads=3,
        inference_gguf_batch_size=64,
        inference_timeout_seconds=120,
        inference_max_input_chars=12000,
        inference_max_retries=3,
        inference_max_concurrency=5,
        inference_fallback_enabled=True,
    )


class FakeResponse:
    def __init__(self, payload=None):
        self.payload = payload or {
            "message": {"role": "assistant", "content": "A short neutral job description."},
            "prompt_eval_count": 21,
            "eval_count": 8,
        }

    def raise_for_status(self):
        pass

    def json(self):
        return self.payload


class FakeClient:
    calls = []

    def __init__(self, **kwargs):
        self.kwargs = kwargs

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        pass

    def post(self, url, json):
        self.calls.append((url, json, self.kwargs))
        return FakeResponse()


class OllamaCpuTests(unittest.TestCase):
    def setUp(self):
        FakeClient.calls.clear()

    def test_remote_ollama_endpoints_are_rejected(self):
        s = settings()
        s.ollama_base_url = "https://ollama.com"
        with self.assertRaises(ValueError):
            OllamaProvider(s)
        s.ollama_base_url = "http://127.0.0.1:11434"
        self.assertEqual(OllamaProvider(s).url, s.ollama_base_url)

    def test_cpu_settings_local_models_and_immediate_unload(self):
        s = settings()
        loader = ModelLoader(s)
        with patch("app.inference.providers.ollama_provider.httpx.Client", FakeClient):
            result = LocalCausalProvider(loader, "smollm").generate(
                "Explain this job title simply", max_new_tokens=16
            )
            self.assertEqual(result.completion_tokens, 8)
            self.assertEqual(result.prompt_tokens, 21)
            self.assertEqual(result.model_key, "smollm")
            self.assertEqual(loader.cached_keys, ())
            self.assertEqual(len(FakeClient.calls), 1)
            url, body, client_settings = FakeClient.calls[0]
            self.assertEqual(url, "http://127.0.0.1:11434/api/chat")
            self.assertEqual(body["model"], APPROVED_OLLAMA_TAGS["smollm"])
            self.assertEqual(body["keep_alive"], 0)
            self.assertFalse(body["stream"])
            self.assertEqual(body["options"]["num_gpu"], 0)
            self.assertEqual(body["options"]["num_ctx"], 1024)
            self.assertEqual(body["options"]["num_thread"], 3)
            self.assertEqual(body["options"]["num_batch"], 64)
            self.assertEqual(body["options"]["num_predict"], 16)
            self.assertFalse(client_settings["trust_env"])
            LocalCausalProvider(loader, "phi").generate(
                "Explain technical requirements", max_new_tokens=8
            )
            self.assertEqual(
                FakeClient.calls[1][1]["model"], APPROVED_OLLAMA_TAGS["phi"]
            )
            self.assertNotIn("llama_cpp", sys.modules)

    def test_local_model_handle_never_loads_native_wheel(self):
        loader = ModelLoader(settings())
        with loader.use_language_model("smollm") as handle:
            self.assertEqual(handle, {"model_key": "smollm"})
        with loader.use_language_model("phi") as handle:
            self.assertEqual(handle, {"model_key": "phi"})
        self.assertEqual(loader.cached_keys, ())

    def test_low_ram_and_serial_concurrency(self):
        s = settings()
        # ModelManager imports production secrets/config, so assert its
        # concurrency contract from source in this offline test instead.
        manager_source = (Path(__file__).resolve().parents[1] / "app" /
                          "inference" / "model_manager.py").read_text(encoding="utf-8")
        self.assertIn('settings.inference_runtime in ("gguf", "ollama")', manager_source)
        with self.assertRaises(InsufficientMemory):
            check_headroom("phi", "cpu", runtime="ollama", system_available_gib=3)
        check_headroom("smollm", "cpu", runtime="ollama", system_available_gib=3.5)


class AsyncOllamaGatewayTests(unittest.IsolatedAsyncioTestCase):
    async def test_failure_never_loads_fallback_model(self):
        class BadProvider:
            def __init__(self):
                self.calls = 0

            def generate(self, *_args, **_kwargs):
                self.calls += 1
                raise RuntimeError("The local model is unavailable")

        primary, fallback = BadProvider(), BadProvider()
        manager = SimpleNamespace(
            settings=settings(), policy=ExecutionPolicy(1, 2),
        )
        gateway = InferenceGateway(
            manager, providers={"smollm": primary, "phi": fallback}
        )
        with self.assertRaises(InferenceUnavailable):
            await gateway.generate("Write a job headline")
        self.assertEqual(primary.calls, 1)
        self.assertEqual(fallback.calls, 0)


class OllamaSetupTests(unittest.TestCase):
    def test_modelfile_reuses_local_gguf_and_never_downloads(self):
        path = Path(__file__).resolve().parents[1] / "scripts" / "setup_ollama_models.py"
        spec = importlib.util.spec_from_file_location("ollama_setup_test", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory(prefix="talentx space ") as folder:
            gguf = Path(folder) / "smollm-model.gguf"
            gguf.write_bytes(b"GGUF")
            result = mod.make_modelfile(gguf, context_tokens=1024)
            self.assertIn('FROM "', result)
            self.assertIn(gguf.name, result)
            self.assertIn("PARAMETER num_ctx 1024", result)
        source = path.read_text(encoding="utf-8")
        self.assertNotIn("snapshot_download", source)
        self.assertNotIn("hf_hub_download", source)
        self.assertIn('["ollama", "create", tag, "-f", str(filepath)]', source)


if __name__ == "__main__":
    unittest.main()
