"""Actual HTTP routes reject missing authentication and forged draft fields."""
import unittest
from unittest.mock import AsyncMock

import httpx
from bson import ObjectId
from fastapi import FastAPI

from app.api.v1.controller_dependencies import provide_recruitment_email_controller
from app.api.v1.routes.recruitment_email_routes import router
from app.core.exception_handlers import register_exception_handlers


class EmailHTTPTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        app = FastAPI()
        register_exception_handlers(app)
        app.include_router(router, prefix="/api/v1")
        self.control = AsyncMock()
        app.dependency_overrides[provide_recruitment_email_controller] = lambda: self.control
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver")
        self.root = "/api/v1/organizations/" + str(ObjectId()) + "/recruitment-emails"

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_history_requires_bearer(self):
        response = await self.client.get(self.root)
        self.assertEqual(response.status_code, 401)
        self.control.history.assert_not_awaited()

    async def test_recipient_cannot_be_supplied(self):
        response = await self.client.post(self.root, headers={"Authorization": "Bearer test"},
            json={"kind": "application_status", "application_id": str(ObjectId()), "recipient": "bad@example.com"})
        self.assertEqual(response.status_code, 422)
        self.control.create.assert_not_awaited()
