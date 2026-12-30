"""Opt-in isolated real MongoDB claims; never use the configured application DB."""
import asyncio
import os
import unittest
from datetime import timedelta
from uuid import uuid4

from bson import ObjectId
from pymongo import AsyncMongoClient

from app.repositories.recruitment_email_repository import RecruitmentEmailRepository, now


@unittest.skipUnless(os.getenv("TALENTX_TEST_MONGO_URI"), "isolated MongoDB URI required")
class MongoLedgerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = AsyncMongoClient(os.environ["TALENTX_TEST_MONGO_URI"], serverSelectionTimeoutMS=5000)
        self.db = self.client["talentx_phase10_test_" + uuid4().hex]
        self.repo = RecruitmentEmailRepository(self.db)
        self.tenant, self.email = ObjectId(), ObjectId()
        self.doc = {"_id": self.email, "tenant_id": self.tenant,
                    "content_hash": "a" * 64, "status": "queued", "attempts": 0,
                    "next_attempt_at": now() - timedelta(seconds=1),
                    "created_at": now(), "updated_at": now()}
        await self.repo.insert(self.doc)

    async def asyncTearDown(self):
        await self.client.drop_database(self.db.name)
        await self.client.close()

    async def test_only_one_worker_and_one_mcp_submission_can_claim(self):
        self.assertIsNone(await self.repo.claim(ObjectId(), self.email))
        claims = await asyncio.gather(*[self.repo.claim(self.tenant, self.email) for _ in range(10)])
        winner, = [claim for claim in claims if claim]
        submissions = await asyncio.gather(*[
            self.repo.begin_submission(self.tenant, self.email, winner["lease"]) for _ in range(10)])
        self.assertEqual(sum(submission is not None for submission in submissions), 1)
        await self.repo.finish(winner, "accepted")
        self.assertEqual((await self.repo.get(self.tenant, self.email))["status"], "accepted")
        self.assertIsNone(await self.repo.claim(self.tenant, self.email))
        self.assertIsNone(await self.repo.get(ObjectId(), self.email))

    async def test_stale_submission_is_unknown_not_replayed(self):
        claim = await self.repo.claim(self.tenant, self.email)
        await self.repo.begin_submission(self.tenant, self.email, claim["lease"])
        await self.repo.collection.update_one({"_id": self.email},
            {"$set": {"lease_until": now() - timedelta(seconds=1)}})
        self.assertEqual(await self.repo.recover_and_due(), [])
        self.assertEqual((await self.repo.get(self.tenant, self.email))["status"], "unknown")
        await self.repo.finish(claim, "accepted")
        self.assertEqual((await self.repo.get(self.tenant, self.email))["status"], "unknown")

    async def test_explicit_retry_has_backoff_and_idempotent_insert(self):
        existing = await self.repo.insert(self.doc)
        self.assertEqual(existing["_id"], self.email)
        claim = await self.repo.claim(self.tenant, self.email)
        await self.repo.finish(claim, "retryable")
        self.assertIsNone(await self.repo.claim(self.tenant, self.email))
        self.assertEqual((await self.repo.get(self.tenant, self.email))["status"], "queued")
