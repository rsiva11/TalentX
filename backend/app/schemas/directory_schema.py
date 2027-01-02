"""Minimal platform directory views; no credentials or private candidate documents."""
from app.schemas.common_schema import BaseResponse, ObjectIdString

class CompanyDirectoryItem(BaseResponse):
    id: ObjectIdString
    name: str
    status: str
    admin_email: str
    website: str | None = None

class UserDirectoryItem(BaseResponse):
    id: ObjectIdString
    email: str
    full_name: str = ""
    account_type: str | None = None
    platform_role: str | None = None
    is_active: bool = False
    email_verified: bool = False

class CompanyDirectoryPage(BaseResponse):
    items: list[CompanyDirectoryItem]
    total: int

class UserDirectoryPage(BaseResponse):
    items: list[UserDirectoryItem]
    total: int
