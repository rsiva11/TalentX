from typing import Annotated 

from bson import ObjectId
from app.repositories.tenant_repository import TenantRepository
from app.security.tenant_context import TenantContext, resolve_tenant_context
from app.security.rbac import Permission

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


# A tenant ID received in a URL is a selector, not permission. A signed token
# and active membership are checked before any tenant repository is constructed.


async def get_verified_tenant_repository(
    database: AsyncDatabase,
    *,
    access_token: str,
    tenant_id: ObjectId,
    collection_name: str,
    permission: Permission,
) -> TenantRepository:
    context = await resolve_tenant_context(
        database, access_token, tenant_id, permission=permission,
    )
    return TenantRepository(database, collection_name, context=context)


def build_tenant_repository(
    database: AsyncDatabase,
    collection_name: str,
    context: TenantContext,
) -> TenantRepository:
    """For service code that already resolved the authenticated tenant context."""
    return TenantRepository(database, collection_name, context=context)
