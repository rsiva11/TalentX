"""Inspect or explicitly apply TalentX database migrations.""" 
import argparse
import asyncio

from app.core.config import get_settings
from app.core.database import connect_db, close_db, get_database
from app.database.collections import CollectionName
from app.database.migrations.runner import MIGRATIONS, run_migrations


async def main(apply: bool, confirm_database: str | None) -> None:
    settings = get_settings()
    print(f"Environment: {settings.app_env}")
    print(f"Database: {settings.mongodb_database}")
    if apply and confirm_database != settings.mongodb_database:
        raise SystemExit("Supply --confirm-database with the exact configured database name")
    await connect_db()
    try:
        database = get_database()
        if apply:
            applied = await run_migrations(database)
            print("Applied: " + (", ".join(applied) or "none; already current"))
        else:
            ledger = database[CollectionName.MIGRATIONS.value]
            for version, _ in MIGRATIONS:
                record = await ledger.find_one({"version": version})
                print(f"{version}: {'applied' if record else 'pending'}")
    finally:
        await close_db()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Apply pending migrations")
    parser.add_argument("--confirm-database", help="Exact database name for write operations")
    args = parser.parse_args()
    asyncio.run(main(args.apply, args.confirm_database))
