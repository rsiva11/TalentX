"""Production agent adapter contracts exercised against stubbed domain-service interfaces.

No external inference is performed: tests verify real orchestration wiring,
validated input, identity forwarding, payload isolation and error propagation.
"""
import unittest
from contextlib import ExitStack
from unittest.mock import AsyncMock, MagicMock, patch

from bson import ObjectId

from app.orchestration.graph_builder import build_agent_graph
from app.orchestration.state import AgentName, AgentRequest

TENANT = ObjectId("692000000000000000000001")
RESUME = ObjectId("692000000000000000000002")
JOB = ObjectId("692000000000000000000003")
APPLICATION = ObjectId("692000000000000000000004")
TOKEN = "verified-actor-access-token"

OPERATIONS = {
    AgentName.RESUME_PROCESSING: ("ResumeService", "process", {"resume_id": str(RESUME)}),
    AgentName.CANDIDATE_SELECTION: (
        "CandidateSelectionService", "preview",
        {"resume_id": str(RESUME), "job_id": str(JOB)},
    ),
    AgentName.BIAS_AUDIT: (
        "BiasAuditService", "audit",
        {"resume_id": str(RESUME), "job_id": str(JOB)},
    ),
    AgentName.QUESTIONNAIRE_PREPARATION: (
        "AssessmentService", "generate_draft",
        {"job_id": str(JOB), "count": 3, "difficulty": "beginner"},
    ),
    AgentName.DEBATE_PANEL: (
        "EvaluationService", "panel", {"application_id": str(APPLICATION)},
    ),
    AgentName.PREDICTIVE_SUCCESS: (
        "PredictiveSuccessService", "experiment", {"samples": 200, "seed": 5},
    ),
    AgentName.CAREER_COACH: (
        "CareerCoachService", "plan",
        {"resume_id": str(RESUME), "job_id": str(JOB)},
    ),
    AgentName.INTERVIEW_ASSISTANT: (
        "MockInterviewService", "start", {"job_id": str(JOB), "question_count": 3},
    ),
    AgentName.JOB_INTELLIGENCE: (
        "JobIntelligenceService", "analyze_organization_job",
        {"job_id": str(JOB)},
    ),
    AgentName.KNOWLEDGE_ASSISTANT: (
        "KnowledgeService", "ask", {"question": "How does TalentX work?"},
    ),
    AgentName.RESUME_INTELLIGENCE: (
        "ResumeIntelligenceService", "chat",
        {"resume_id": str(RESUME), "question": "How can I improve?"},
    ),
    AgentName.JOB_DESCRIPTION_GENERATOR: (
        "JobDescriptionService", "generate", {
            "role": "Backend Developer", "salary_lpa_min": 5,
            "salary_lpa_max": 10, "experience_min_years": 1,
            "experience_max_years": 3, "location": "Chennai",
            "employment_type": "full_time", "work_mode": "hybrid",
            "mandatory_skills": ["Python"],
        },
    ),
}


class ProductionAdapterTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Import the production implementation, not an AST-only approximation.
        from app.orchestration import agent_handlers as adapters

        self.adapters = adapters
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.methods = {}
        self.factories = {}
        for name, method, _ in OPERATIONS.values():
            service = MagicMock()
            operation = AsyncMock(return_value={"service": name, "method": method})
            setattr(service, method, operation)
            factory = MagicMock(return_value=service)
            self.stack.enter_context(patch.object(adapters, name, factory))
            self.methods[name] = operation
            self.factories[name] = factory
        self.registry = adapters.build_service_registry(object(), TOKEN, TENANT)

    async def test_all_twelve_real_adapters_forward_to_correct_services(self):
        self.assertEqual(set(self.registry.handlers), set(AgentName))
        requests = [
            AgentRequest(
                agent=agent, tenant_id=str(TENANT),
                correlation_id=agent.value, payload=payload,
            )
            for agent, (_, _, payload) in OPERATIONS.items()
        ]
        graph = build_agent_graph(self.registry, maximum_parallel=4)
        result = await graph.ainvoke({
            "requests": [req.model_dump(mode="json") for req in requests],
        })
        self.assertEqual(len(result["results"]), len(AgentName))
        self.assertEqual(len(result["events"]), len(AgentName))
        self.assertTrue(all(r["status"] == "completed" for r in result["results"]))
        self.assertTrue(all(e["status"] == "completed" for e in result["events"]))
        self.assertEqual(
            {r["agent"] for r in result["results"]}, {a.value for a in AgentName},
        )
        for agent, (service_name, _, _) in OPERATIONS.items():
            self.methods[service_name].assert_awaited_once()
            self.factories[service_name].assert_called_once()
            args = self.methods[service_name].await_args.args
            self.assertEqual(args[0], TOKEN, agent.value)
            self.assertNotIn(TOKEN, str(result["results"]))

        # All specified IDs must be parsed from strings into BSON values.
        self.assertEqual(self.methods["ResumeService"].await_args.args[1], RESUME)
        self.assertEqual(
            self.methods["CandidateSelectionService"].await_args.args[1:],
            (RESUME, JOB),
        )
        self.assertEqual(
            self.methods["EvaluationService"].await_args.args[1:],
            (TENANT, APPLICATION),
        )
        self.assertEqual(
            self.methods["JobIntelligenceService"].await_args.args[1:],
            (TENANT, JOB),
        )
        self.assertEqual(
            self.methods["AssessmentService"].await_args.args[1], TENANT,
        )
        self.assertEqual(
            self.methods["JobDescriptionService"].await_args.args[1], TENANT,
        )
        self.assertEqual(
            self.methods["ResumeIntelligenceService"].await_args.args[1], RESUME,
        )

    async def test_wrong_tenant_cannot_call_domain_services(self):
        request = AgentRequest(
            agent=AgentName.RESUME_PROCESSING,
            tenant_id=str(ObjectId("692000000000000000000099")),
            correlation_id="wrong-tenant", payload={"resume_id": str(RESUME)},
        )
        with self.assertRaises(PermissionError):
            await self.registry.execute(request)
        for method in self.methods.values():
            method.assert_not_awaited()

    async def test_schema_validation_precedes_sensitive_service_call(self):
        request = AgentRequest(
            agent=AgentName.QUESTIONNAIRE_PREPARATION,
            tenant_id=str(TENANT), correlation_id="bad-payload",
            payload={"job_id": "invalid-object-id"},
        )
        with self.assertRaises(ValueError):
            await self.registry.execute(request)
        self.methods["AssessmentService"].assert_not_awaited()

    async def test_service_errors_do_not_leak_to_graph_results(self):
        self.methods["ResumeService"].side_effect = RuntimeError(
            "internal-secret-connection-string"
        )
        request = AgentRequest(
            agent=AgentName.RESUME_PROCESSING,
            tenant_id=str(TENANT), correlation_id="failed",
            payload={"resume_id": str(RESUME)},
        )
        graph = build_agent_graph(self.registry)
        result = await graph.ainvoke({
            "requests": [request.model_dump(mode="json")],
        })
        self.assertEqual(result["results"][0]["status"], "failed")
        self.assertEqual(
            result["results"][0]["error_code"], "AGENT_EXECUTION_FAILED",
        )
        self.assertNotIn("internal-secret", str(result))
