from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pymongo.errors import PyMongoError

from app.core.config import settings
from app.core.database import (
    connect_db,
    close_db,
    get_database,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await connect_db()
        yield
    finally:
        await close_db()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/")
async def root():
    return {"message": "TalentX API is running"}


@app.get("/health/database")
async def database_health():
    try:
        db = get_database()
        await db.command("ping")

        return {
            "status": "healthy",
            "database": db.name,
            "connection": "successful",
        }

    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed",
        )
