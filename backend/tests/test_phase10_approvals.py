"""Approval authorization and immutable payload tests with synthetic data."""
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from bson import ObjectId
from cryptography.fernet import Fernet
from pydantic import SecretStr, ValidationError

from app.core.exceptions import ConflictException, ForbiddenException, NotFoundException
from app.mcp.email_templates import digest, seal
from app.schemas.recruitment_email_schema import EmailApproval, EmailDraft
from app.security.rbac import OrganizationRole
from app.services.recruitment_email_service import RecruitmentEmailService
from app.repositories.recruitment_email_repository import now


class ApprovalTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tenant, self.email_id, self.hr, self.admin = [ObjectId() for _ in range(4)]
        self.settings = SimpleNamespace(recruitment_email_enabled=True,
            data_encryption_key=SecretStr(Fernet.generate_key().decode()))
        self.payload = {"recipient": "candidate@example.com", "subject": "Offer",
                        "body": "approved wording", "offer_text": "approved wording", "version": "v1"}
        self.doc = {"_id": self.email_id, "tenant_id": self.tenant, "application_id": ObjectId(),
                    "resource_id": ObjectId(), "kind": "offer_letter", "status": "draft",
                    "attempts": 0, "created_at": now(), "updated_at": now(),
                    "payload": seal(self.settings, self.payload), "content_hash": digest(self.payload)}
        self.service = RecruitmentEmailService({"recruitment_emails": object()})
        self.repo = AsyncMock()
        self.repo.get.return_value = self.doc
        self.repo.member.return_value = True
        self.service.repo = self.repo
        self.actor = patch.object(self.service, "actor", new_callable=AsyncMock).start()
        self.actor.return_value = SimpleNamespace(role=OrganizationRole.RECRUITER, user_id=self.hr)
        self.addCleanup(patch.stopall)
        patch("app.services.recruitment_email_service.get_settings", return_value=self.settings).start()
        self.snapshot = patch("app.services.recruitment_email_service.snapshot", new_callable=AsyncMock).start()
        self.snapshot.return_value = self.payload

        async def transition(tenant, email_id, old, new, **fields):
            return {**self.doc, **fields, "status": new}
        self.repo.transition.side_effect = transition
        self.body = EmailApproval(content_hash=self.doc["content_hash"])

    async def test_offer_requires_hr_then_independent_admin(self):
        result = await self.service.approve("token", self.tenant, self.email_id, self.body)
        self.assertEqual(result.status, "pending_admin")
        self.doc.update(status="pending_admin", hr_approved_by=self.hr)
        with self.assertRaises(ForbiddenException):
            await self.service.approve("token", self.tenant, self.email_id, self.body)
        self.actor.return_value = SimpleNamespace(role=OrganizationRole.ORGANIZATION_ADMIN, user_id=self.admin)
        result = await self.service.approve("token", self.tenant, self.email_id, self.body)
        self.assertEqual(result.status, "queued")
        self.assertEqual(result.admin_approved_by, str(self.admin))

    async def test_admin_cannot_bypass_hr_and_changed_recipient_cannot_send(self):
        self.actor.return_value = SimpleNamespace(role=OrganizationRole.ORGANIZATION_ADMIN, user_id=self.admin)
        with self.assertRaises(ForbiddenException):
            await self.service.approve("token", self.tenant, self.email_id, self.body)
        self.actor.return_value = SimpleNamespace(role=OrganizationRole.RECRUITER, user_id=self.hr)
        self.snapshot.return_value = {**self.payload, "recipient": "changed@example.com"}
        with self.assertRaises(ConflictException):
            await self.service.approve("token", self.tenant, self.email_id, self.body)
        self.repo.transition.assert_not_awaited()

    async def test_cross_tenant_missing_and_wrong_digest(self):
        self.repo.get.return_value = None
        with self.assertRaises(NotFoundException):
            await self.service.get("token", ObjectId(), self.email_id)
        self.repo.get.return_value = self.doc
        with self.assertRaises(ConflictException):
            await self.service.approve("token", self.tenant, self.email_id,
                                       EmailApproval(content_hash="0" * 64))

    def test_public_contract_rejects_recipient_and_forged_approval(self):
        with self.assertRaises(ValidationError):
            EmailDraft(kind="application_status", application_id=str(ObjectId()), recipient="evil@example.com")
        with self.assertRaises(ValidationError):
            EmailApproval(content_hash="0" * 64, hr_approved_by=str(ObjectId()))
