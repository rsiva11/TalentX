"""Measure local model quality, latency, memory and throughput (real weights needed).

Example: cd backend && python scripts/run_benchmarks.py --iterations 2
Writes no candidate text, API credentials or personally identifying information.
"""
import argparse
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.inference.contracts import Complexity
from app.inference.gateway import InferenceGateway
from app.inference.model_manager import get_model_manager
from benchmarks.latency_benchmark import latency_summary
from benchmarks.memory_benchmark import memory_snapshot
from benchmarks.quality_benchmark import SAMPLES, expected_match
from benchmarks.throughput_benchmark import tokens_per_second


async def benchmark(iterations: int, models: list[str]) -> dict:
    gateway = InferenceGateway(get_model_manager())
    results = {}
    for key in models:
        complexity = Complexity.COMPLEX if key == "phi" else Complexity.LIGHTWEIGHT
        latencies, exact, completion_tokens = [], 0, 0
        failures = []
        started = perf_counter()
        for _ in range(iterations):
            for prompt, expected in SAMPLES:
                try:
                    result = await gateway.generate(prompt, complexity=complexity, max_new_tokens=32)
                    # Fallback results are not attributed to the requested model.
                    if result.model_key != key:
                        failures.append("fallback_used")
                        continue
                    latencies.append(result.latency_seconds)
                    completion_tokens += result.completion_tokens
                    exact += expected_match(result.text, expected)
                except Exception as exc:
                    failures.append(type(exc).__name__)
        elapsed = perf_counter() - started
        results[key] = {
            "runs": len(latencies),
            "failures": failures,
            "quality_match_rate": (round(exact / len(latencies), 3) if latencies else None),
            "latency": latency_summary(latencies),
            "completion_tokens_per_sec": tokens_per_second(completion_tokens, elapsed),
            "memory": memory_snapshot(),
        }
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "benchmarks": results,
        "note": "Synthetic non-sensitive prompts; no hiring fairness claims or model scores inferred.",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", choices=["smollm", "phi"],
                        default=["smollm", "phi"])
    parser.add_argument("--iterations", type=int, default=2)
    parser.add_argument("--output", type=Path, default=Path("benchmarks/results/phase6.json"))
    args = parser.parse_args()
    if not 1 <= args.iterations <= 20:
        parser.error("iterations must be 1 to 20")
    result = asyncio.run(benchmark(args.iterations, args.models))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Measured actual model results at {args.output}")
    if any(data["runs"] == 0 for data in result["benchmarks"].values()):
        raise SystemExit("One or more model benchmarks could not complete")


if __name__ == "__main__":
    main()
