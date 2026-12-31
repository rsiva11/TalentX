"""Offline access regressions; no external services."""
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from bson import ObjectId

from app.core.exceptions import ForbiddenException, NotFoundException, UnauthorizedException
from app.security.candidate_access import require_candidate, candidate_selector
from app.repositories.resume_repository import ResumeRepository
from app.services.candidate_picture_service import CandidatePictureStore
from app.services.resume_service import ResumeService


class CandidateAccessTests(unittest.IsolatedAsyncioTestCase):
    async def test_identity_rejects_role_and_password_changes(self):
        owner = ObjectId()
        users = AsyncMock()
        valid = {"is_active": True, "email_verified": True,
                 "account_type": "candidate", "password_version": 2}
        with patch("app.security.candidate_access.decode_access_claims",
                   return_value=(owner, "session", 2)):
            users.by_id.return_value = valid
            self.assertEqual(await require_candidate("token", users), owner)
            for fields in ({"account_type": "hr"}, {"platform_role": "platform_admin"},
                           {"email_verified": False}):
                users.by_id.return_value = {**valid, **fields}
                with self.assertRaises(ForbiddenException):
                    await require_candidate("token", users)
            users.by_id.return_value = {**valid, "password_version": 3}
            with self.assertRaises(UnauthorizedException):
                await require_candidate("token", users)

    async def test_owner_selector_cannot_be_mongo_operator(self):
        repo = ResumeRepository.__new__(ResumeRepository)
        repo.collection = AsyncMock()
        for owner in (None, {"$ne": None}, str(ObjectId())):
            with self.assertRaises(ForbiddenException):
                await repo.get(owner, ObjectId())
        with self.assertRaises(NotFoundException):
            await repo.get(ObjectId(), {"$ne": None})
        repo.collection.find_one.assert_not_awaited()
        with self.assertRaises(NotFoundException):
            candidate_selector(ObjectId(), {"$ne": None})

    async def test_picture_delete_does_not_delete_foreign_file(self):
        owner, picture = ObjectId(), ObjectId()
        store = CandidatePictureStore.__new__(CandidatePictureStore)
        store.files, store.bucket = AsyncMock(), AsyncMock()
        store.files.find_one.return_value = None
        await store.delete(owner, picture)
        store.files.find_one.assert_awaited_once_with(
            {"_id": picture, "metadata.candidate_id": owner})
        store.bucket.delete.assert_not_awaited()

    async def test_resume_delete_rejects_wrong_owner_record(self):
        service = ResumeService.__new__(ResumeService)
        service._candidate = AsyncMock(return_value=ObjectId())
        service.resumes = AsyncMock()
        service.resumes.get.return_value = {"candidate_id": ObjectId(), "file_id": ObjectId()}
        service.bucket = AsyncMock()
        with self.assertRaises(NotFoundException):
            await service.delete("token", ObjectId())
        service.resumes.delete.assert_not_awaited()
        service.bucket.delete.assert_not_awaited()
