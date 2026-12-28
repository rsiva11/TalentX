"""Memory-aware, per-model isolated local benchmarks (no candidate data).

Each requested model runs in a separate Python child process. This prevents
SmolLM2 and Phi from occupying RAM simultaneously and ensures that the OS
reclaims memory after a model finishes or its subprocess exits unexpectedly.
No gateway retry/fallback is used: a failed model must never load another one.
"""
import argparse
from contextlib import nullcontext
import asyncio
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmarks.latency_benchmark import latency_summary
from benchmarks.memory_benchmark import OllamaMemorySampler, memory_snapshot
from benchmarks.quality_benchmark import SAMPLES, expected_match
from benchmarks.resource_policy import InsufficientMemory, check_headroom
from benchmarks.throughput_benchmark import tokens_per_second

MODEL_KEYS = ("smollm", "phi")


def failed_report(status: str, message: str) -> dict:
    return {
        "status": status, "runs": 0, "error": message,
        "quality_match_rate": None,
        "latency": latency_summary([]),
        "completion_tokens_per_sec": None,
        "memory": None,
    }


def resolve_device(settings) -> str:
    if settings.inference_device != "auto":
        return settings.inference_device
    import torch
    return "cuda" if torch.cuda.is_available() else "cpu"


def benchmark_model(key: str, iterations: int, max_new_tokens: int) -> dict:
    """Called exclusively in a short-lived process; no async retry workers."""
    from app.core.config import get_settings
    from app.inference.model_loader import ModelLoader
    from app.inference.providers.phi_provider import LocalCausalProvider

    settings = get_settings()
    device = resolve_device(settings)
    headroom = check_headroom(key, device, runtime=settings.inference_runtime)
    loader = ModelLoader(settings)
    print(
        f"[{key}] {settings.inference_runtime} {device.upper()} "
        f"memory check passed: {headroom}",
        flush=True,
    )

    # Cold model loading is measured separately. Failed loads are NOT retried.
    loading_started = perf_counter()
    loader.load(key)
    load_seconds = (
        None if settings.inference_runtime == "ollama"
        else round(perf_counter() - loading_started, 3)
    )
    # Ollama loads weights on the first HTTP generation request. Record
    # that latency as part of the first generation, not a fake pre-load time.
    provider = LocalCausalProvider(loader, key)
    latencies, matched, tokens = [], 0, 0
    started = perf_counter()

    monitor = OllamaMemorySampler() if settings.inference_runtime == "ollama" else nullcontext()
    with monitor:
        for _ in range(iterations):
            for prompt, expected in SAMPLES:
                result = provider.generate(prompt, max_new_tokens=max_new_tokens)
                latencies.append(result.latency_seconds)
                tokens += result.completion_tokens
                matched += expected_match(result.text, expected)

    elapsed = perf_counter() - started
    memory = memory_snapshot()
    if settings.inference_runtime == "ollama":
        memory["ollama_process_rss_peak_mb"] = monitor.peak_rss_mb
        memory["ollama_memory_note"] = (
            "Sampled aggregate Ollama process RSS; may include other Ollama activity, "
            "not an exact model-only memory allocation."
        )
    return {
        "status": "success",
        "runtime": settings.inference_runtime,
        "runs": len(latencies),
        "load_seconds": load_seconds,
        "free_memory_at_start": headroom,
        "quality_match_rate": round(matched / len(latencies), 3),
        "latency": latency_summary(latencies),
        "completion_tokens_per_sec": tokens_per_second(tokens, elapsed),
        "memory": memory,
    }


def run_worker(key: str, output: Path, iterations: int, max_new_tokens: int) -> int:
    try:
        result = benchmark_model(key, iterations, max_new_tokens)
        code = 0
    except InsufficientMemory as exc:
        result = failed_report("skipped_insufficient_memory", str(exc))
        code = 2
    except (KeyboardInterrupt, SystemExit):
        raise
    except Exception as exc:
        result = failed_report("failed", f"{type(exc).__name__}: {exc}")
        code = 1
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    if code:
        print(f"[{key}] {result['status']}: {result['error']}", file=sys.stderr, flush=True)
    else:
        print(f"[{key}] benchmark completed", flush=True)
    return code


def run_isolated(
    models: list[str], iterations: int, max_new_tokens: int,
    timeout_seconds: int,
) -> dict:
    """Sequential subprocesses, never parallel, with hard timeout per model."""
    results = {}
    with TemporaryDirectory(prefix="talentx_benchmark_") as temporary:
        for key in models:
            output = Path(temporary) / f"{key}.json"
            command = [
                sys.executable, str(Path(__file__).resolve()),
                "--worker-model", key, "--worker-output", str(output),
                "--iterations", str(iterations),
                "--max-new-tokens", str(max_new_tokens),
            ]
            print(f"Running {key} in an isolated process...", flush=True)
            try:
                completed = subprocess.run(
                    command, check=False, timeout=timeout_seconds,
                )
            except subprocess.TimeoutExpired:
                results[key] = failed_report(
                    "timed_out", f"Process exceeded {timeout_seconds} seconds and was stopped"
                )
                continue
            if not output.is_file():
                results[key] = failed_report(
                    "failed", f"Worker exited with status {completed.returncode} without results"
                )
                continue
            try:
                results[key] = json.loads(output.read_text(encoding="utf-8"))
            except (ValueError, OSError) as exc:
                results[key] = failed_report("failed", f"Unreadable worker report: {type(exc).__name__}")
            if completed.returncode and results[key]["status"] == "success":
                results[key] = failed_report("failed", f"Worker exited with status {completed.returncode}")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Safely benchmark one local model at a time; skip unsafe RAM pressure"
    )
    parser.add_argument("--models", nargs="+", choices=MODEL_KEYS, default=["smollm"])
    parser.add_argument("--iterations", type=int, default=1)
    parser.add_argument("--max-new-tokens", type=int, default=16)
    parser.add_argument("--timeout-seconds", type=int, default=600)
    parser.add_argument("--output", type=Path, default=Path("benchmarks/results/phase6.json"))
    parser.add_argument("--worker-model", choices=MODEL_KEYS, help=argparse.SUPPRESS)
    parser.add_argument("--worker-output", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not 1 <= args.iterations <= 20:
        parser.error("--iterations must be between 1 and 20")
    if not 1 <= args.max_new_tokens <= 128:
        parser.error("--max-new-tokens must be between 1 and 128")
    if not 30 <= args.timeout_seconds <= 7200:
        parser.error("--timeout-seconds must be between 30 and 7200")
    if args.worker_model:
        if args.worker_output is None:
            parser.error("Internal worker requires --worker-output")
        raise SystemExit(run_worker(
            args.worker_model, args.worker_output, args.iterations, args.max_new_tokens
        ))
    if args.worker_output is not None:
        parser.error("--worker-output is only valid for a worker")
    results = run_isolated(
        list(dict.fromkeys(args.models)), args.iterations, args.max_new_tokens,
        args.timeout_seconds,
    )
    result = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "benchmarks": results,
        "note": (
            "Measured synthetic prompts only; models run in separate processes. "
            "Memory thresholds are protective estimates; no hiring-quality conclusions."
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Benchmark report: {args.output}", flush=True)
    for name, row in results.items():
        print(f"  {name}: {row['status']} ({row['runs']} successful runs)", flush=True)
        if row.get("error"):
            print(f"    {row['error']}", flush=True)
    if any(row["status"] != "success" for row in results.values()):
        raise SystemExit("One or more model benchmarks were skipped or failed; see report")


if __name__ == "__main__":
    main()
