"""Phase 9 HTTP contract tests for the real FastAPI workflow routes.

ASGI in-process requests avoid DB/network access; only the controller dependency
is overridden. Authentication tokens, identifier validation, and request schemas
are exercised as production HTTP behavior.
"""
import unittest
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
from bson import ObjectId
from fastapi import FastAPI

from app.api.v1.controller_dependencies import provide_workflow_controller
from app.api.v1.routes.workflow_routes import router as workflow_router
from app.core.exception_handlers import register_exception_handlers

TENANT = str(ObjectId("692000000000000000000001"))
APPLICATION = str(ObjectId("692000000000000000000002"))
THREAD = str(uuid4())
ROOT = f"/api/v1/organizations/{TENANT}"


class WorkflowHTTPTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.app = FastAPI()
        register_exception_handlers(self.app)
        self.app.include_router(workflow_router, prefix="/api/v1")
        self.control = AsyncMock()
        self.control.start.return_value = {"status": "pending_review"}
        self.control.get.return_value = {"status": "pending_review"}
        self.control.review.return_value = {"status": "acknowledged"}
        self.control.cancel.return_value = {"status": "cancelled"}
        self.control.recover.return_value = {"status": "pending_review"}
        self.app.dependency_overrides[provide_workflow_controller] = lambda: self.control
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app),
            base_url="http://testserver",
        )

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_missing_bearer_rejected_by_all_workflow_endpoints(self):
        paths = [
            ("POST", f"{ROOT}/applications/{APPLICATION}/workflows"),
            ("GET", f"{ROOT}/workflows/{THREAD}"),
            ("POST", f"{ROOT}/workflows/{THREAD}/cancel"),
            ("POST", f"{ROOT}/workflows/{THREAD}/recover"),
            ("POST", f"{ROOT}/workflows/{THREAD}/review"),
        ]
        for verb, path in paths:
            response = await self.client.request(verb, path)
            self.assertEqual(response.status_code, 401, path)
        self.control.start.assert_not_awaited()
        self.control.get.assert_not_awaited()
        self.control.review.assert_not_awaited()
        self.control.cancel.assert_not_awaited()
        self.control.recover.assert_not_awaited()

    async def test_authorized_start_and_review_use_normalized_ids(self):
        headers = {"Authorization": "Bearer test-session"}
        started = await self.client.post(
            f"{ROOT}/applications/{APPLICATION}/workflows", headers=headers,
        )
        self.assertEqual(started.status_code, 200)
        self.control.start.assert_awaited_once_with(
            "test-session", ObjectId(TENANT), ObjectId(APPLICATION),
        )
        reviewed = await self.client.post(
            f"{ROOT}/workflows/{THREAD}/review",
            headers=headers, json={"approved": True, "note": "Reviewed"},
        )
        self.assertEqual(reviewed.status_code, 200)
        args = self.control.review.await_args.args
        self.assertEqual(args[:3], ("test-session", ObjectId(TENANT), THREAD))
        self.assertTrue(args[3].approved)
        self.assertEqual(args[3].note, "Reviewed")

    async def test_caller_cannot_forge_review_actor_or_arbitrary_fields(self):
        response = await self.client.post(
            f"{ROOT}/workflows/{THREAD}/review",
            headers={"Authorization": "Bearer test-session"},
            json={"approved": True, "reviewer_id": "forged-recruiter"},
        )
        self.assertEqual(response.status_code, 422)
        self.control.review.assert_not_awaited()

    async def test_invalid_identifiers_are_rejected_before_controller(self):
        headers = {"Authorization": "Bearer test-session"}
        response = await self.client.post(
            f"/api/v1/organizations/invalid/applications/{APPLICATION}/workflows",
            headers=headers,
        )
        self.assertEqual(response.status_code, 400)
        response = await self.client.get(
            f"{ROOT}/workflows/not-a-uuid", headers=headers,
        )
        self.assertEqual(response.status_code, 400)
        self.control.start.assert_not_awaited()
        self.control.get.assert_not_awaited()

    async def test_invalid_review_body_rejected(self):
        response = await self.client.post(
            f"{ROOT}/workflows/{THREAD}/review",
            headers={"Authorization": "Bearer test-session"},
            json={"approved": "maybe"},
        )
        self.assertEqual(response.status_code, 422)
        self.control.review.assert_not_awaited()

    async def test_all_workflow_control_routes_dispatch_to_controller(self):
        headers = {"Authorization": "Bearer test-session"}
        calls = [
            ("GET", self.control.get, f"{ROOT}/workflows/{THREAD}"),
            ("POST", self.control.cancel, f"{ROOT}/workflows/{THREAD}/cancel"),
            ("POST", self.control.recover, f"{ROOT}/workflows/{THREAD}/recover"),
        ]
        for verb, method, path in calls:
            response = await self.client.request(verb, path, headers=headers)
            self.assertEqual(response.status_code, 200, path)
            method.assert_awaited_once_with("test-session", ObjectId(TENANT), THREAD)
