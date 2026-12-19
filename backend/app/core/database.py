from pymongo import AsyncMongoClient

from app.core.config import settings


client = AsyncMongoClient(
    settings.MONGODB_URI,
    serverSelectionTimeoutMS=5000,
)

database = client[settings.MONGODB_DB_NAME]


async def connect_db():
    await client.admin.command("ping")
    print("MongoDB Atlas connected successfully")


async def close_db():
    await client.close()
    print("MongoDB connection closed")


def get_database():
    return database
