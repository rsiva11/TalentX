import unittest
from unittest.mock import AsyncMock, patch
from app.services.directory_service import DirectoryService
from app.core.exceptions import ForbiddenException

class DirectoryServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_unauthorized_read_denied_before_repository(self):
        service = DirectoryService({"organizations": None, "users": None})
        service.repo.user_page = AsyncMock()
        with patch("app.services.directory_service.require_platform_admin", new=AsyncMock(side_effect=ForbiddenException())):
            with self.assertRaises(ForbiddenException):
                await service.users("token", "", None, 20, 0)
        service.repo.user_page.assert_not_awaited()
