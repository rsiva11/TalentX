"""Offline GGUF integration tests: no model checkpoints or llama-cpp wheel needed."""
import asyncio
import sys
import tempfile
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app.inference.contracts import GenerationResult, InferenceUnavailable
from app.inference.execution_policy import ExecutionPolicy
from app.inference.gateway import InferenceGateway
from app.inference.model_loader import ModelLoader
from app.inference.model_registry import model_registry
from app.inference.providers.phi_provider import LocalCausalProvider
from benchmarks.resource_policy import InsufficientMemory, check_headroom


class FakeLlama:
    instances = []

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.closed = False
        self.instances.append(self)

    def tokenize(self, prompt, add_bos=False):
        return [1, 2, 3, 4]

    def create_chat_completion(self, **kwargs):
        self.last_call = kwargs
        return {
            "choices": [{"message": {"content": "Candidate-facing neutral feedback."}}],
            "usage": {"prompt_tokens": 17, "completion_tokens": 5},
        }

    def close(self):
        self.closed = True


def fake_settings(base: Path):
    return SimpleNamespace(
        inference_runtime="gguf",
        inference_device="cpu",
        gguf_path=base,
        inference_gguf_context_tokens=1024,
        inference_gguf_threads=3,
        inference_gguf_batch_size=64,
        inference_max_input_chars=12000,
        inference_max_retries=3,
        inference_fallback_enabled=True,
        inference_timeout_seconds=10,
        inference_max_concurrency=5,
    )


class RegistryAndMemoryTests(unittest.TestCase):
    def test_allowlisted_sources_and_quantization(self):
        registry = model_registry()
        self.assertEqual(registry["smollm"].gguf_repo,
                         "HuggingFaceTB/SmolLM2-1.7B-Instruct-GGUF")
        self.assertTrue(registry["smollm"].gguf_filename.endswith("q4_k_m.gguf"))
        self.assertEqual(registry["phi"].gguf_repo,
                         "tensorblock/Phi-3.5-mini-instruct-GGUF")
        self.assertEqual(registry["phi"].gguf_filename, "Phi-3.5-mini-instruct-Q4_K_M.gguf")
        self.assertEqual(registry["bge"].gguf_repo, "")

    def test_gguf_memory_gate_with_laptop_ram(self):
        with self.assertRaises(InsufficientMemory):
            check_headroom("smollm", "cpu", runtime="gguf", system_available_gib=2.0)
        check_headroom("smollm", "cpu", runtime="gguf", system_available_gib=5.98)
        check_headroom("phi", "cpu", runtime="gguf", system_available_gib=5.98)
        with self.assertRaises(InsufficientMemory):
            check_headroom("phi", "cpu", runtime="gguf", system_available_gib=4)
        with self.assertRaises(ValueError):
            check_headroom("phi", "cuda", runtime="gguf", system_available_gib=50)

    def test_gguf_uses_one_model_and_releases_previous(self):
        FakeLlama.instances.clear()
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            for key in ("smollm", "phi"):
                spec = model_registry()[key]
                checkpoint = base / key / spec.gguf_filename
                checkpoint.parent.mkdir(parents=True, exist_ok=True)
                checkpoint.write_bytes(b"GGUFplaceholder")
            settings = fake_settings(base)
            loader = ModelLoader(settings)
            module = types.ModuleType("llama_cpp")
            module.Llama = FakeLlama
            with patch.dict(sys.modules, {"llama_cpp": module}), patch(
                "benchmarks.resource_policy.check_headroom", return_value={}
            ):
                with loader.use_language_model("smollm") as instance:
                    self.assertEqual(instance.kwargs["n_ctx"], 1024)
                    self.assertEqual(instance.kwargs["n_gpu_layers"], 0)
                    self.assertEqual(instance.kwargs["n_threads"], 3)
                    self.assertTrue(instance.kwargs["use_mmap"])
                    self.assertEqual(set(loader.cached_keys), {"smollm"})
                    response = LocalCausalProvider(loader, "smollm").generate(
                        "Explain this job in simple terms", max_new_tokens=12,
                    )
                    self.assertEqual(response.completion_tokens, 5)
                with loader.use_language_model("phi") as second:
                    self.assertEqual(set(loader.cached_keys), {"phi"})
                    self.assertIsNot(second, instance)
                    self.assertTrue(instance.closed)
                self.assertEqual(len(FakeLlama.instances), 2)

    def test_missing_weights_fail_without_attempting_download(self):
        with tempfile.TemporaryDirectory() as directory:
            loader = ModelLoader(fake_settings(Path(directory)))
            with patch("benchmarks.resource_policy.check_headroom", return_value={}):
                with self.assertRaisesRegex(InferenceUnavailable, "GGUF checkpoint missing"):
                    loader.load("smollm")

    def test_ollama_downloader_selects_gguf_not_transformers(self):
        import ast
        from pathlib import Path
        source = (Path(__file__).resolve().parents[1] / "scripts" /
                  "download_models.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        conditions = [
            node.test for node in ast.walk(tree)
            if isinstance(node, ast.If)
            and "causal_lm" in ast.unparse(node.test)
            and "runtime" in ast.unparse(node.test)
        ]
        self.assertEqual(len(conditions), 1)
        selected = next(
            node for node in ast.walk(conditions[0])
            if isinstance(node, ast.Compare)
            and isinstance(node.left, ast.Name)
            and node.left.id == "runtime"
        )
        self.assertEqual(set(ast.literal_eval(selected.comparators[0])),
                         {"ollama", "gguf"})
        self.assertIn("download_gguf_model(spec, destination)", source)

    def test_downloader_is_single_file_not_transformers_snapshot(self):
        import ast
        path = Path(__file__).resolve().parents[1] / "scripts" / "download_models.py"
        content = path.read_text(encoding="utf-8")
        self.assertIn("download_gguf_model(spec, destination)", content)
        tree = ast.parse(content)
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
                  and n.name == "download_gguf_model")
        calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Name) and n.func.id == "hf_hub_download"]
        self.assertEqual(len(calls), 1)
        self.assertIn("local_dir", [kw.arg for kw in calls[0].keywords])


class LowMemoryGatewayTests(unittest.IsolatedAsyncioTestCase):
    async def test_gguf_failure_does_not_retry_or_fallback(self):
        class BrokenProvider:
            def __init__(self):
                self.calls = 0

            def generate(self, *_args, **_kwargs):
                self.calls += 1
                raise RuntimeError("weight file cannot open")

        a, b = BrokenProvider(), BrokenProvider()
        manager = SimpleNamespace(
            settings=fake_settings(Path(".")),
            policy=ExecutionPolicy(1, 2),
        )
        gateway = InferenceGateway(manager, providers={"smollm": a, "phi": b})
        with self.assertRaises(InferenceUnavailable):
            await gateway.generate("Short job title")
        self.assertEqual(a.calls, 1)
        self.assertEqual(b.calls, 0)


if __name__ == "__main__":
    unittest.main()
