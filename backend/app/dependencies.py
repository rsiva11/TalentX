from typing import Annotated

from bson import ObjectId
from app.repositories.base_repository import BaseRepository

from fastapi import Depends
from pymongo.asynchronous.database import AsyncDatabase
from redis.asyncio import Redis

from app.core.config import Settings, get_settings
from app.core.database import get_database
from app.database.redis import redis_manager

from app.controllers.system_controller import (
    SystemController,
)
from app.services.system_service import SystemService


# Configuration dependency

SettingsDependency = Annotated[
    Settings,
    Depends(get_settings),
]


# MongoDB dependency

async def get_mongodb() -> AsyncDatabase:
    return get_database()


MongoDBDependency = Annotated[
    AsyncDatabase,
    Depends(get_mongodb),
]


# Redis dependency

async def get_redis() -> Redis:
    return redis_manager.client


RedisDependency = Annotated[
    Redis,
    Depends(get_redis),
]


# System service dependency

def get_system_service(
    settings: SettingsDependency,
) -> SystemService:

    return SystemService(settings)


SystemServiceDependency = Annotated[
    SystemService,
    Depends(get_system_service),
]


# System controller dependency

def get_system_controller(
    service: SystemServiceDependency,
) -> SystemController:

    return SystemController(service)


SystemControllerDependency = Annotated[
    SystemController,
    Depends(get_system_controller),
]


# Repository construction for future domain dependencies.
# Tenant IDs must come from verified authorization context, never request input.


def build_tenant_repository(
    database: AsyncDatabase, collection_name: str, tenant_id: ObjectId,
) -> BaseRepository:
    return BaseRepository(database, collection_name, tenant_id=tenant_id)
