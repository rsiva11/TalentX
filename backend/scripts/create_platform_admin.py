"""Bootstrap the first TalentX platform admin, once, from a trusted terminal. 

Usage: uv run python -m scripts.create_platform_admin --email admin@example.com --confirm-database talentx_dev

This script does NOT expose a public registration API. It requires an empty
users collection, an explicit target database, an interactive terminal and a
MongoDB replica set supporting transactions. Future admins need a separate
approved, audited provisioning workflow.
"""
import argparse
import asyncio
import getpass
import sys
from datetime import datetime, timezone

from bson import ObjectId
from pydantic import EmailStr, TypeAdapter
from pymongo.errors import DuplicateKeyError

from app.core.config import get_settings
from app.core.database import close_db, connect_db, get_database
from app.database.collections import CollectionName
from app.security.password_manager import hash_password
from app.security.rbac import PlatformRole


async def create_first_admin(email: str, hashed_password: str) -> None:
    db = get_database()
    # Do not overwrite or promote any existing user, including an attacker-created one.
    if await db[CollectionName.USERS.value].count_documents({}, limit=1):
        raise RuntimeError("Bootstrap refused: users already exist; use reviewed recovery workflow")
    await db[CollectionName.USERS.value].create_index(
        "email", unique=True, name="uq_users_email",
    )
    # Collection creation is outside the transaction; singleton _id provides a
    # permanent bootstrap claim and concurrent callers cannot both succeed.
    if "platform_bootstrap" not in await db.list_collection_names():
        await db.create_collection("platform_bootstrap")
    admin_id = ObjectId()
    now = datetime.now(timezone.utc)

    async def commit(session):
        if await db[CollectionName.USERS.value].count_documents({}, limit=1, session=session):
            raise RuntimeError("Bootstrap refused: users already exist")
        await db["platform_bootstrap"].insert_one({
            "_id": "first_platform_admin", "user_id": admin_id, "created_at": now,
        }, session=session)
        await db[CollectionName.USERS.value].insert_one({
            "_id": admin_id, "email": email, "password_hash": hashed_password,
            "platform_role": PlatformRole.PLATFORM_ADMIN.value, "is_active": True,
            "created_at": now, "updated_at": now,
        }, session=session)

    async with db.client.start_session() as session:
        await session.with_transaction(commit)
    print("Platform Admin created successfully.")
    print(f"Admin email: {email}")
    print(f"Admin id: {admin_id}")


def check_password() -> str:
    if not sys.stdin.isatty():
        raise SystemExit("Interactive terminal is required for the admin password")
    password = getpass.getpass("Platform Admin password (12-1024 characters): ")
    confirm = getpass.getpass("Confirm password: ")
    if password != confirm:
        raise SystemExit("Passwords do not match")
    if len(password) < 12 or len(password) > 1024:
        raise SystemExit("Password must be 12-1024 characters")
    return hash_password(password)


async def main(email: str, confirm_database: str, hashed_password: str):
    settings = get_settings()
    if confirm_database != settings.mongodb_database:
        raise SystemExit("Database confirmation does not match active configuration")
    await connect_db()
    try:
        await create_first_admin(email, hashed_password)
    finally:
        await close_db()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True)
    parser.add_argument("--confirm-database", required=True)
    args = parser.parse_args()
    email = str(TypeAdapter(EmailStr).validate_python(args.email)).lower()
    if not email or email != args.email.strip().lower():
        parser.error("Supply a normalized email address")
    secret_hash = check_password()
    try:
        asyncio.run(main(email, args.confirm_database, secret_hash))
    except DuplicateKeyError:
        raise SystemExit("Bootstrap already claimed or user email already exists") from None
