"""Offline orchestration and deletion-order regression tests."""
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from bson import ObjectId

from app.orchestration.workflows.resume_graph import process_candidate_resume
from app.services.resume_service import ResumeService


class ResumeWorkflowTests(unittest.IsolatedAsyncioTestCase):
    async def test_orchestration_injects_local_gateway_and_private_index(self):
        owner, resume = ObjectId(), ObjectId()
        db = MagicMock()
        profile = MagicMock()
        with (
            patch("app.orchestration.workflows.resume_graph.ResumeRepository") as repo,
            patch("app.orchestration.workflows.resume_graph.UserRepository") as users,
            patch("app.orchestration.workflows.resume_graph.local_inference") as gateway,
            patch("app.orchestration.workflows.resume_graph.get_vector_store") as store,
            patch("app.orchestration.workflows.resume_graph.ResumeProcessingAgent") as agent,
        ):
            users.return_value.by_id = AsyncMock(return_value={"full_name": "Example Candidate"})
            agent.return_value.run = AsyncMock(return_value=profile)
            result = await process_candidate_resume(db, owner, resume)
            self.assertIs(result, profile)
            repo.assert_called_once_with(db)
            agent.assert_called_once_with(
                repository=repo.return_value,
                gateway=gateway.return_value,
                vector_store=store.return_value,
            )
            agent.return_value.run.assert_awaited_once_with(owner, resume, known_name="Example Candidate")

    async def test_delete_removes_index_before_mongo_record(self):
        owner, resume = ObjectId(), ObjectId()
        service = ResumeService.__new__(ResumeService)
        service._candidate = AsyncMock(return_value=owner)
        service.resumes = MagicMock()
        service.resumes.get = AsyncMock(return_value={
            "_id": resume, "candidate_id": owner, "file_id": ObjectId(), "processing": {"index_status": "indexed"}
        })
        service.files = MagicMock()
        service.files.find_one = AsyncMock(return_value=None)
        order = []
        async def delete_mongo(*args):
            order.append("mongo")
            return True
        async def delete_vector(*args):
            order.append("vector")
        service.resumes.delete = AsyncMock(side_effect=delete_mongo)
        service.bucket = MagicMock()
        service.bucket.delete = AsyncMock()
        service.audit = MagicMock()
        service.audit.record = AsyncMock()
        store = MagicMock()
        store.delete_source = AsyncMock(side_effect=delete_vector)
        with patch("app.database.chromadb.get_vector_store", return_value=store):
            await service.delete("token", resume)
        self.assertEqual(order, ["vector", "mongo"])
        store.delete_source.assert_awaited_once_with(str(owner), str(resume))

    async def test_failed_index_cleanup_does_not_delete_mongo_resume(self):
        owner, resume = ObjectId(), ObjectId()
        service = ResumeService.__new__(ResumeService)
        service._candidate = AsyncMock(return_value=owner)
        service.resumes = MagicMock()
        service.resumes.get = AsyncMock(return_value={
            "candidate_id": owner, "file_id": ObjectId(), "processing": {"index_status": "pending"}
        })
        service.resumes.delete = AsyncMock()
        service.files = MagicMock()
        service.files.find_one = AsyncMock(return_value=None)
        store = MagicMock()
        store.delete_source = AsyncMock(side_effect=RuntimeError("index unavailable"))
        with patch("app.database.chromadb.get_vector_store", return_value=store):
            with self.assertRaises(RuntimeError):
                await service.delete("token", resume)
        service.resumes.delete.assert_not_awaited()
