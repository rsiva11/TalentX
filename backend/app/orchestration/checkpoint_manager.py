"""MongoDBSaver 0.5.x requires a separate synchronous PyMongo client.

Async LangGraph operations use the saver's executor-backed aget/aput methods.
The client's lifetime is the FastAPI application lifetime.
"""
from __future__ import annotations

from threading import Lock

from langgraph.checkpoint.mongodb import MongoDBSaver
from pymongo import MongoClient

from app.core.config import get_settings

_lock = Lock()
_client: MongoClient | None = None
_saver: MongoDBSaver | None = None


def get_checkpoint_saver() -> MongoDBSaver:
    global _client, _saver
    with _lock:
        if _saver is None:
            settings = get_settings()
            _client = MongoClient(
                settings.mongodb_uri.get_secret_value(),
                maxPoolSize=settings.mongodb_max_pool_size,
                serverSelectionTimeoutMS=settings.mongodb_timeout_ms,
                connectTimeoutMS=settings.mongodb_timeout_ms,
                connect=False,
            )
            _saver = MongoDBSaver(_client, db_name=settings.mongodb_database)
        return _saver


def close_checkpoint_saver() -> None:
    global _client, _saver
    with _lock:
        if _client is not None:
            _client.close()
        _client = None
        _saver = None
