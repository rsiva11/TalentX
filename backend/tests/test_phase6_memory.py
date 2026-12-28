"""Benchmark RAM protections and isolated-process contracts (no weights loaded)."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from benchmarks.resource_policy import InsufficientMemory, check_headroom


class MemoryPolicyTests(unittest.TestCase):
    def test_cpu_rejects_low_available_ram_before_model_loading(self):
        with self.assertRaisesRegex(InsufficientMemory, "10 GiB"):
            check_headroom("smollm", "cpu", system_available_gib=4.5)
        with self.assertRaisesRegex(InsufficientMemory, "22 GiB"):
            check_headroom("phi", "cpu", system_available_gib=15)
        report = check_headroom("smollm", "cpu", system_available_gib=12)
        self.assertEqual(report["device"], "cpu")
        self.assertIsNone(report["free_gpu_memory_gib"])

    def test_cuda_requires_free_gpu_ram_and_system_ram(self):
        with self.assertRaises(InsufficientMemory):
            check_headroom("smollm", "cuda", system_available_gib=8, gpu_free_gib=2)
        report = check_headroom(
            "smollm", "cuda", system_available_gib=8, gpu_free_gib=8,
        )
        self.assertEqual(report["free_gpu_memory_gib"], 8.0)
        with self.assertRaises(ValueError):
            check_headroom("unknown", "cpu", system_available_gib=100)

    def test_benchmark_script_does_not_call_retrying_gateway(self):
        source = (Path(__file__).resolve().parents[1] /
                  "scripts" / "run_benchmarks.py").read_text(encoding="utf-8")
        self.assertNotIn("InferenceGateway", source)
        self.assertIn("subprocess.run(", source)
        self.assertIn("check_headroom(key, device, runtime=settings.inference_runtime)", source)
        self.assertIn('default=["smollm"]', source)

    def test_benchmark_worker_reports_skip_without_loading(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "run_benchmarks.py"
        spec = importlib.util.spec_from_file_location("benchmark_script_for_tests", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "failure.json"
            with patch.object(module, "benchmark_model", side_effect=InsufficientMemory("RAM too low")):
                exit_code = module.run_worker("smollm", output, 1, 16)
            report = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(exit_code, 2)
            self.assertEqual(report["status"], "skipped_insufficient_memory")
            self.assertEqual(report["runs"], 0)

    def test_ollama_memory_sampling_counts_ollama_not_python(self):
        from benchmarks.memory_benchmark import OllamaMemorySampler
        import psutil
        sampler = OllamaMemorySampler()
        ollama = SimpleNamespace(info={
            "name": "ollama_llama_server.exe",
            "memory_info": SimpleNamespace(rss=512 * 1048576),
        })
        python = SimpleNamespace(info={
            "name": "python.exe",
            "memory_info": SimpleNamespace(rss=128 * 1048576),
        })
        with patch.object(psutil, "process_iter", return_value=[ollama, python]):
            sampler.sample()
        self.assertEqual(sampler.peak_rss_mb, 512.0)

    def test_models_are_measured_in_separate_serial_processes(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "run_benchmarks.py"
        spec = importlib.util.spec_from_file_location("benchmark_script_serial_test", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        seen = []

        def fake_subprocess(command, **kwargs):
            self.assertEqual(kwargs["check"], False)
            self.assertEqual(kwargs["timeout"], 600)
            path = Path(command[command.index("--worker-output") + 1])
            model = command[command.index("--worker-model") + 1]
            seen.append(model)
            path.write_text('{"status":"success","runs":3}', encoding="utf-8")
            return SimpleNamespace(returncode=0)

        with patch.object(module.subprocess, "run", side_effect=fake_subprocess):
            results = module.run_isolated(["smollm", "phi"], 1, 16, 600)
        self.assertEqual(seen, ["smollm", "phi"])
        self.assertEqual(results["phi"]["runs"], 3)
        self.assertEqual(results["smollm"]["status"], "success")


if __name__ == "__main__":
    unittest.main()
