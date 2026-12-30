"""Run opt-in Phase 9 deployment readiness smoke checks.

Examples (from backend/):
    python scripts/verify_phase9_runtime.py
    python scripts/verify_phase9_runtime.py --check-chromadb --check-inference

The default check uses isolated, randomly named MongoDB collections inside the
configured application database, deleting only those collections afterward. It does not read or modify tenant/application records.
Inference and Chroma checks run existing local hardware-specific smoke scripts.
Passing here does not certify actual tenant records or all twelve live agents.
"""
from __future__ import annotations

import argparse
import asyncio
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from langgraph.checkpoint.mongodb import MongoDBSaver
from langgraph.types import Command
from pymongo import MongoClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.orchestration.workflows.recruitment_graph import build_recruitment_graph


async def verify_mongo_checkpoint() -> None:
    settings = get_settings()
    uri = settings.mongodb_uri.get_secret_value()
    # Atlas database users may be scoped to only MONGODB_DATABASE.
    # Restrict smoke-test writes to unique collections within that database.
    prefix = "phase9_smoke_" + uuid4().hex + "_"
    checkpoints = prefix + "checkpoints"
    writes = prefix + "checkpoint_writes"
    client = MongoClient(
        uri, serverSelectionTimeoutMS=settings.mongodb_timeout_ms,
        connectTimeoutMS=settings.mongodb_timeout_ms,
    )
    try:
        client.admin.command("ping")
        saver_options = {
            "db_name": settings.mongodb_database,
            "checkpoint_collection_name": checkpoints,
            "writes_collection_name": writes,
        }
        graph = build_recruitment_graph(
            checkpointer=MongoDBSaver(client, **saver_options),
        )
        thread = str(uuid4())
        config = {"configurable": {"thread_id": thread}}
        paused = await graph.ainvoke({
            "evidence": {
                "application_id": str(uuid4()), "job_id": str(uuid4()),
                "required_skills": ["Python"], "assessment_scores": [],
            },
        }, config)
        assert paused["report"]["advisory_only"] is True
        assert (await graph.aget_state(config)).next == ("human_review",)
        reloaded = build_recruitment_graph(
            checkpointer=MongoDBSaver(client, **saver_options),
        )
        assert (await reloaded.aget_state(config)).next == ("human_review",)
        outcome = await reloaded.ainvoke(Command(resume={
            "approved": False, "reviewer_id": "phase9-smoke",
            "note": "Synthetic non-hiring smoke test",
        }), config)
        assert outcome["status"] == "review_declined"
        assert (await reloaded.aget_state(config)).next == ()
    finally:
        try:
            # Never drop the application's database or shared checkpoint collections.
            # Attempt cleanup even if saver construction or graph execution fails.
            database = client[settings.mongodb_database]
            database.drop_collection(checkpoints)
            database.drop_collection(writes)
        finally:
            client.close()


def existing_check(script: str) -> None:
    backend = Path(__file__).resolve().parents[1]
    completed = subprocess.run(
        [sys.executable, str(backend / "scripts" / script)],
        cwd=backend, check=False,
    )
    if completed.returncode:
        raise RuntimeError(f"{script} failed with exit code {completed.returncode}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check-chromadb", action="store_true",
        help="Run real CPU BGE/ChromaDB tenant-isolation checks in a temporary index",
    )
    parser.add_argument(
        "--check-inference", action="store_true",
        help="Check locally configured Ollama models without generating content",
    )
    args = parser.parse_args()
    print("Phase 9: checking isolated MongoDB checkpoint pause/recovery/resume", flush=True)
    try:
        asyncio.run(verify_mongo_checkpoint())
        print("MongoDB checkpoint persistence and human-review resume: PASS", flush=True)
        if args.check_chromadb:
            existing_check("check_chromadb.py")
            print("ChromaDB/BGE isolated tenant index: PASS", flush=True)
        if args.check_inference:
            existing_check("check_inference_runtime.py")
            print("Local Ollama model registration: PASS", flush=True)
    except Exception as exc:
        # Avoid exposing URI values, credentials, or sensitive backend details.
        raise SystemExit(f"Phase 9 readiness check FAILED ({type(exc).__name__}).") from None
    print(
        "Selected Phase 9 smoke checks PASS. This is not full deployment certification.",
        flush=True,
    )


if __name__ == "__main__":
    main()
