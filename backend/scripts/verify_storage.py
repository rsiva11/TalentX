"""Check GridFS storage validation, optionally perform a database round trip.""" 
import argparse
import asyncio

from bson import ObjectId

from app.core.config import get_settings
from app.core.database import close_db, connect_db, get_database
from app.core.exceptions import BadRequestException, NotFoundException
from app.services.storage_service import StorageService, _validate_content, _validated_filename


def check_validation() -> None:
    allowed = set(get_settings().allowed_file_extensions)
    assert _validated_filename("sample.txt", allowed) == ("sample.txt", "txt")
    _validate_content(b"hello", "txt")
    for name in ("../sample.txt", "sample.exe", "folder\\sample.pdf"):
        try:
            _validated_filename(name, allowed)
        except BadRequestException:
            pass
        else:
            raise AssertionError(f"Unsafe filename accepted: {name}")
    print("Storage validation: PASS")


async def roundtrip(confirm_database: str) -> None:
    settings = get_settings()
    if confirm_database != settings.mongodb_database:
        raise SystemExit("Database confirmation mismatch")
    await connect_db()
    try:
        tenant_id, other_tenant, owner_id = ObjectId(), ObjectId(), ObjectId()
        service = StorageService(get_database(), tenant_id=tenant_id)
        foreign = StorageService(get_database(), tenant_id=other_tenant)
        payload = b"TalentX temporary storage test\n"
        stored = await service.upload(filename="gridfs_check.txt", content=payload, owner_id=owner_id)
        try:
            assert (await service.get_info(stored.id)).sha256 == stored.sha256
            assert await service.download(stored.id) == payload
            try:
                await foreign.download(stored.id)
            except NotFoundException:
                pass
            else:
                raise AssertionError("Cross-tenant download was permitted")
            print("GridFS round trip and tenant isolation: PASS")
        finally:
            await service.delete(stored.id)
    finally:
        await close_db()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roundtrip", action="store_true", help="Create and remove a temporary GridFS file")
    parser.add_argument("--confirm-database", help="Required database name for roundtrip writes")
    args = parser.parse_args()
    check_validation()
    if args.roundtrip:
        if not args.confirm_database:
            parser.error("--confirm-database is required for --roundtrip")
        asyncio.run(roundtrip(args.confirm_database))
