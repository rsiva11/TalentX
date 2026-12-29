"""Offline phase 6 tests: no weight downloads, vector server, or credentials."""
import asyncio
import ast
import json
import unittest
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

from pydantic import BaseModel, ConfigDict, Field

from app.inference.contracts import Complexity, GenerationResult, InvalidModelOutput
from app.inference.execution_policy import ExecutionPolicy
from app.inference.fallback_manager import fallback_for
from app.inference.gateway import InferenceGateway
from app.inference.model_registry import model_registry
from app.inference.model_router import ModelRouter
from app.inference.quality.output_validator import json_instruction, parse_json_response
from app.inference.quality.retry_policy import is_memory_exhaustion
from app.prompts.prompt_loader import render_prompt
from app.prompts.prompt_versioning import available_prompts, prompt_digest
from app.rag.vector_store import ChromaVectorStore


class Output(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: str
    confidence: float = Field(ge=0, le=1)


class ModelAndPromptTests(unittest.TestCase):
    def test_model_prefetch_limits_files_and_handles_windows_without_symlink_privileges(self):
        # Verify the downloader's real AST so this test never contacts the Hub.
        path = Path(__file__).resolve().parents[1] / "scripts" / "download_models.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        downloader = next(
            node for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "download_hf_snapshot"
        )
        snapshots = [
            call for call in ast.walk(downloader)
            if isinstance(call, ast.Call)
            and isinstance(call.func, ast.Name)
            and call.func.id == "snapshot_download"
        ]
        self.assertEqual(len(snapshots), 1)
        keywords = {kw.arg: kw.value for kw in snapshots[0].keywords}
        self.assertIn("allow_patterns", keywords)
        self.assertIn("max_workers", keywords)
        windows = keywords["max_workers"]
        self.assertIsInstance(windows, ast.IfExp)
        self.assertEqual(windows.body.value, 1)
        self.assertEqual(windows.orelse.value, 4)
        # Include model and tokenizer formats, exclude huge ONNX exports.
        constant = next(n for n in tree.body if isinstance(n, ast.Assign)
                        and any(isinstance(t, ast.Name) and t.id == "MODEL_ALLOW_PATTERNS"
                                for t in n.targets))
        patterns = ast.literal_eval(constant.value)
        self.assertIn("*.safetensors", patterns)
        self.assertIn("*.json", patterns)
        self.assertNotIn("*.onnx", patterns)
        self.assertNotIn("*.onnx_data", patterns)

    def test_registry_is_approved_models_only(self):
        registry = model_registry()
        self.assertEqual(set(registry), {"smollm", "phi", "whisper", "piper", "bge"})
        self.assertEqual(registry["bge"].dimensions, 384)
        self.assertEqual(registry["smollm"].model_id, "HuggingFaceTB/SmolLM2-1.7B-Instruct")
        self.assertEqual(registry["phi"].model_id, "microsoft/Phi-3.5-mini-instruct")

    def test_router_chooses_models_and_supports_explicit_complexity(self):
        router = ModelRouter()
        self.assertEqual(router.select("Write a short job title"), "smollm")
        self.assertEqual(router.select("Analyze the technical requirements"), "phi")
        self.assertEqual(router.select("Short request", complexity=Complexity.COMPLEX), "phi")
        self.assertEqual(router.select("Analyze", complexity=Complexity.LIGHTWEIGHT), "smollm")
        with self.assertRaises(ValueError):
            router.select("   ")

    def test_fallback_is_allowlisted(self):
        self.assertEqual(fallback_for("smollm", True), "phi")
        self.assertEqual(fallback_for("phi", True), "smollm")
        self.assertIsNone(fallback_for("phi", False))
        self.assertIsNone(fallback_for("unsupported", True))

    def test_strict_json_output(self):
        obj = parse_json_response('{"label":"job","confidence":0.75}', Output)
        self.assertEqual(obj.label, "job")
        with self.assertRaises(InvalidModelOutput):
            parse_json_response('{"label":"job","confidence":1.5}', Output)
        with self.assertRaises(InvalidModelOutput):
            parse_json_response('{"label":"job","confidence":0.5,"extra":"leak"}', Output)
        with self.assertRaises(InvalidModelOutput):
            parse_json_response("this is not JSON", Output)
        self.assertIn("schema", json_instruction(Output))

    def test_prompt_versions_are_frozen_and_rendered_as_data(self):
        self.assertEqual(available_prompts()["resume_feedback"], ["v1"])
        self.assertEqual(len(prompt_digest("resume_feedback", "v1")), 64)
        text = '{{ 7 * 7 }}'
        rendered = render_prompt("resume_feedback", "v1", resume_text=text, instructions="Improve wording")
        self.assertIn(text, rendered)
        self.assertNotIn("49", rendered)
        with self.assertRaises(ValueError):
            render_prompt("resume_feedback", "v2", resume_text="a", instructions="b")
        with self.assertRaises(Exception):
            render_prompt("resume_feedback", "v1", resume_text="a")

    def test_admin_route_separated_into_controller_and_service(self):
        root = Path(__file__).resolve().parents[1] / "app"
        api_path = root / "api" / "v1" / "routes" / "inference_admin_routes.py"
        source = api_path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        routes = set()
        for node in tree.body:
            if isinstance(node, ast.AsyncFunctionDef):
                for decorator in node.decorator_list:
                    if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute):
                        if isinstance(decorator.func.value, ast.Name) and decorator.func.value.id == "router":
                            routes.add(decorator.args[0].value)
        self.assertEqual(routes, {"/models", "/generate", "/json", "/transcribe", "/speak"})
        wiring = (root / "api" / "v1" / "controller_dependencies.py").read_text(encoding="utf-8")
        self.assertIn("provide_inference_admin_get_controller", source)
        self.assertNotIn("from app.services.", source)
        self.assertIn("InferenceController(InferenceService(db))", wiring)
        self.assertIn("require_platform_admin", (root / "services" / "inference_service.py").read_text(encoding="utf-8"))

    def test_benchmarks_exist_for_all_four_metrics(self):
        root = Path(__file__).resolve().parents[1] / "benchmarks"
        for metric in ["quality", "latency", "memory", "throughput"]:
            path = root / (metric + "_benchmark.py")
            self.assertTrue(path.is_file())
            ast.parse(path.read_text(encoding="utf-8"))


@dataclass
class FakeSettings:
    inference_max_input_chars: int = 12000
    inference_fallback_enabled: bool = True
    inference_max_retries: int = 0


class DummyProvider:
    def __init__(self, key: str, failures: int = 0):
        self.key = key
        self.failures = failures
        self.calls = 0

    def generate(self, prompt, *, max_new_tokens=None):
        self.calls += 1
        if self.calls <= self.failures:
            raise RuntimeError("provider not ready")
        return GenerationResult(
            text='{"label":"job","confidence":0.75}', model_key=self.key,
            model_id=self.key, prompt_tokens=10, completion_tokens=8,
            latency_seconds=0.01, attempts=1,
        )


class FakeEmbeddings:
    def encode(self, texts, *, is_query=False):
        return [[0.0] * 383 + [1.0] for _ in texts]


class FakeCollection:
    def __init__(self):
        self.metadata = {"embedding_model": "BAAI/bge-small-en-v1.5"}
        self.saved = []
        self.filter = None
        self.deleted = None

    def upsert(self, **kwargs):
        self.saved.append(kwargs)

    def query(self, **kwargs):
        self.filter = kwargs["where"]
        return {"documents": [["text", "other"]],
                "metadatas": [[{"tenant_id": "1" * 24, "source_id": "2" * 24, "chunk_id": "a"},
                                {"tenant_id": "3" * 24, "source_id": "4" * 24, "chunk_id": "b"}]],
                "distances": [[0.1, 0.5]]}

    def delete(self, **kwargs):
        self.deleted = kwargs


class FakeChroma:
    def __init__(self):
        self.collection = FakeCollection()

    def get_or_create_collection(self, **kwargs):
        return self.collection


class AsyncModelsTests(unittest.IsolatedAsyncioTestCase):
    async def test_gateway_routes_and_falls_back(self):
        smollm = DummyProvider("smollm", failures=1)
        phi = DummyProvider("phi")
        manager = SimpleNamespace(
            settings=FakeSettings(), policy=ExecutionPolicy(2, 2),
        )
        gateway = InferenceGateway(manager, {"smollm": smollm, "phi": phi})
        result = await gateway.generate("Short text")
        self.assertEqual(result.model_key, "phi")
        self.assertTrue(result.used_fallback)
        self.assertEqual(result.attempts, 2)

    async def test_gateway_memory_error_does_not_retry_or_fallback(self):
        class OutOfMemoryProvider(DummyProvider):
            def generate(self, prompt, *, max_new_tokens=None):
                self.calls += 1
                raise RuntimeError("DefaultCPUAllocator: can't allocate memory")

        from app.inference.contracts import InferenceUnavailable
        settings = FakeSettings(inference_max_retries=3)
        manager = SimpleNamespace(
            settings=settings, policy=ExecutionPolicy(1, 2),
        )
        smollm = OutOfMemoryProvider("smollm")
        phi = DummyProvider("phi")
        gateway = InferenceGateway(manager, {"smollm": smollm, "phi": phi})
        with self.assertRaises(InferenceUnavailable):
            await gateway.generate("Short text")
        self.assertEqual(smollm.calls, 1)
        self.assertEqual(phi.calls, 0)
        self.assertTrue(is_memory_exhaustion(MemoryError()))
        self.assertFalse(is_memory_exhaustion(RuntimeError("temporary failure")))

    async def test_gateway_timeout_does_not_start_other_model(self):
        import time
        from app.inference.contracts import InferenceUnavailable

        class SlowProvider(DummyProvider):
            def generate(self, prompt, *, max_new_tokens=None):
                self.calls += 1
                time.sleep(0.08)
                raise RuntimeError("slow load")

        manager = SimpleNamespace(
            settings=FakeSettings(inference_max_retries=3),
            policy=ExecutionPolicy(1, 0.015),
        )
        smollm = SlowProvider("smollm")
        phi = DummyProvider("phi")
        gateway = InferenceGateway(manager, {"smollm": smollm, "phi": phi})
        with self.assertRaises(InferenceUnavailable):
            await gateway.generate("Short text")
        self.assertEqual(smollm.calls, 1)
        self.assertEqual(phi.calls, 0)
        # Ensure the shielded work finishes before the test event loop closes.
        await asyncio.sleep(0.09)

    async def test_gateway_structured_json(self):
        manager = SimpleNamespace(
            settings=FakeSettings(), policy=ExecutionPolicy(1, 2),
        )
        gateway = InferenceGateway(manager, {
            "smollm": DummyProvider("smollm"),
            "phi": DummyProvider("phi"),
        })
        obj, record = await gateway.generate_json("Extract one label", Output)
        self.assertEqual(obj.label, "job")
        self.assertEqual(record.model_key, "smollm")

    async def test_thread_timeout_does_not_release_capacity_early(self):
        import threading
        active = threading.Event()
        release = threading.Event()

        def slow_job():
            active.set()
            release.wait(2)
            return "slow"

        policy = ExecutionPolicy(1, 0.04)
        with self.assertRaises(asyncio.TimeoutError):
            await policy.run(slow_job)
        self.assertTrue(active.is_set())
        # Work is still running. Semaphore remains taken.
        self.assertEqual(policy.semaphore._value, 0)
        release.set()
        await asyncio.sleep(0.05)
        self.assertEqual(policy.semaphore._value, 1)

    async def test_chroma_tenant_filters_and_384_dimensional_upsert(self):
        fake = FakeChroma()
        settings = SimpleNamespace(vector_index_name="talentx_vector_index")
        store = ChromaVectorStore(settings, FakeEmbeddings(), client=fake)
        await store.upsert("1" * 24, "2" * 24, "a", "A recruiting knowledge snippet")
        saved = fake.collection.saved[0]
        self.assertEqual(len(saved["embeddings"][0]), 384)
        self.assertEqual(saved["metadatas"][0]["tenant_id"], "1" * 24)
        results = await store.query("1" * 24, "find recruiters")
        self.assertEqual(fake.collection.filter, {"tenant_id": "1" * 24})
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["source_id"], "2" * 24)
        await store.delete_source("1" * 24, "2" * 24)
        self.assertIn("$and", fake.collection.deleted["where"])
        with self.assertRaises(ValueError):
            await store.query("invalid_tenant", "test")


if __name__ == "__main__":
    unittest.main()
