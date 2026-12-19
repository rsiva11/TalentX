from fastapi import APIRouter

from app.api.v1.system import router as system_router


api_router = APIRouter()


# System API

api_router.include_router(system_router)