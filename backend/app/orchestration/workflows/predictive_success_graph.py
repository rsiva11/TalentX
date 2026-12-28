"""Bounded CPU work off the async event loop; no model artifact persists."""
import asyncio
from app.agents.predictive_success.agent import run_synthetic_experiment

async def run_experimental_analysis(samples: int, seed: int):
    return await asyncio.to_thread(run_synthetic_experiment, samples, seed)
