"""Platform administrator only; read-only identity and company directories."""
from app.repositories.directory_repository import DirectoryRepository
from app.schemas.directory_schema import CompanyDirectoryItem, CompanyDirectoryPage, UserDirectoryItem, UserDirectoryPage
from app.security.authorization import require_platform_admin

class DirectoryService:
    def __init__(self, db):
        self.db = db
        self.repo = DirectoryRepository(db)

    async def companies(self, token, q, status, limit, offset):
        await require_platform_admin(self.db, token)
        rows, total = await self.repo.company_page(q.strip(), status, limit, offset)
        return CompanyDirectoryPage(items=[CompanyDirectoryItem(id=d["_id"], name=d["name"], status=d["status"],
            admin_email=d["admin_email"], website=d.get("website")) for d in rows], total=total)

    async def users(self, token, q, account_type, limit, offset):
        await require_platform_admin(self.db, token)
        rows, total = await self.repo.user_page(q.strip(), account_type, limit, offset)
        return UserDirectoryPage(items=[UserDirectoryItem(id=d["_id"], email=d["email"], full_name=d.get("full_name") or "",
            account_type=d.get("account_type"), platform_role=d.get("platform_role"),
            is_active=d.get("is_active") is True, email_verified=d.get("email_verified") is True) for d in rows], total=total)
