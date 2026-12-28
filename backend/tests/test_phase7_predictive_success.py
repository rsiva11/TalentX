"""Focused offline tests: reproducibility and admin authorization."""
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from app.agents.predictive_success import run_synthetic_experiment
from app.services.predictive_success_service import PredictiveSuccessService

class PredictiveSuccessTests(unittest.TestCase):
    def test_deterministic_synthetic_metrics(self):
        first = run_synthetic_experiment(240, 42)
        second = run_synthetic_experiment(240, 42)
        self.assertEqual(first, second)
        self.assertEqual(first.train_count + first.test_count, 240)
        self.assertFalse(first.real_person_scoring_allowed)
        self.assertTrue(first.synthetic_only)

class AuthorizationTests(unittest.IsolatedAsyncioTestCase):
    async def test_admin_authorization_precedes_training(self):
        service = PredictiveSuccessService(MagicMock())
        body = MagicMock(samples=200, seed=42)
        with (
            patch("app.services.predictive_success_service.require_platform_admin",
                  new_callable=AsyncMock, side_effect=PermissionError),
            patch("app.services.predictive_success_service.run_experimental_analysis",
                  new_callable=AsyncMock) as run,
        ):
            with self.assertRaises(PermissionError):
                await service.experiment("invalid", body)
            run.assert_not_awaited()
