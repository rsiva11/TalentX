"""Phase 5 structural checks. Uses only the standard library.

These tests protect module imports, declared endpoints and API boundaries.
They do not replace MongoDB/Redis/email integration or authorization tests.
"""
import ast
import unittest
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
APP = BACKEND / "app"
ROUTES = APP / "api" / "v1" / "routes"

# Required public API contracts for Phase 5 steps 45-58.
ENDPOINTS = {
    45: [
        ("candidate_routes", "post", "/profile"),
        ("candidate_routes", "get", "/profile"),
        ("candidate_routes", "patch", "/profile"),
        ("candidate_routes", "delete", "/profile"),
    ],
    46: [
        ("company_routes", "get", "/profile"),
        ("company_routes", "patch", "/profile"),
        ("hr_routes", "post", "/organizations/{tenant_id}/hr/invite"),
    ],
    47: [
        ("job_routes", "post", ""),
        ("job_routes", "patch", "/{job_id}"),
        ("job_routes", "post", "/{job_id}/publish"),
        ("job_routes", "post", "/{job_id}/close"),
    ],
    48: [("job_search_routes", "get", ""), ("job_search_routes", "get", "/{job_id}")],
    49: [("application_routes", "post", "/jobs/{job_id}/applications")],
    50: [
        ("application_routes", "get", "/applications/me"),
        ("application_routes", "patch", "/organizations/{tenant_id}/applications/{application_id}/status"),
    ],
    51: [
        ("resume_routes", "post", ""),
        ("resume_routes", "get", "/{resume_id}/download"),
    ],
    52: [
        ("resume_builder_routes", "get", "/templates"),
        ("resume_builder_routes", "get", "/templates/{template_id}/download"),
        ("resume_builder_routes", "post", "/drafts"),
        ("resume_builder_routes", "put", "/drafts/{draft_id}"),
        ("resume_builder_routes", "get", "/drafts/{draft_id}/download"),
    ],
    53: [("ats_routes", "get", "/{resume_id}/ats")],
    54: [("candidate_routes", "patch", "/profile")],
    55: [
        ("assessment_routes", "post", "/organizations/{tenant_id}/assessments"),
        ("assessment_routes", "post", "/applications/me/{application_id}/assessments/{assessment_id}/submit"),
        ("assessment_routes", "get", "/organizations/{tenant_id}/assessments/{assessment_id}/results"),
    ],
    56: [
        ("interview_routes", "post", "/organizations/{tenant_id}/interviews"),
        ("interview_routes", "post", "/organizations/{tenant_id}/interviews/{interview_id}/feedback"),
        ("interview_routes", "post", "/interviews/me/{interview_id}/check-in"),
    ],
    57: [
        ("hiring_routes", "post", "/organizations/{tenant_id}/hiring/recommendations"),
        ("hiring_routes", "post", "/organizations/{tenant_id}/hiring/recommendations/{hiring_id}/decision"),
    ],
    58: [
        ("notification_routes", "get", "/me"),
        ("notification_routes", "patch", "/me/read-all"),
        ("support_routes", "post", "/support/tickets"),
        ("support_routes", "post", "/platform/support/tickets/{ticket_id}/reply"),
    ],
}


def parse(path):
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def route_endpoints(path):
    endpoints = set()
    for node in parse(path).body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for deco in node.decorator_list:
            if not (isinstance(deco, ast.Call)
                    and isinstance(deco.func, ast.Attribute)
                    and isinstance(deco.func.value, ast.Name)
                    and deco.func.value.id == "router"):
                continue
            if deco.args and isinstance(deco.args[0], ast.Constant):
                endpoints.add((deco.func.attr.lower(), deco.args[0].value))
    return endpoints


class Phase5StructureTests(unittest.TestCase):
    def test_all_app_sources_parse(self):
        source_paths = sorted(APP.rglob("*.py"))
        self.assertGreater(len(source_paths), 50)
        for path in source_paths:
            with self.subTest(path=str(path.relative_to(BACKEND))):
                parse(path)

    def test_all_fourteen_step_endpoint_contracts(self):
        self.assertEqual(set(ENDPOINTS), set(range(45, 59)))
        discovered = {}
        for step, expected in ENDPOINTS.items():
            for module, method, route in expected:
                if module not in discovered:
                    path = ROUTES / (module + ".py")
                    self.assertTrue(path.is_file(), str(path))
                    discovered[module] = route_endpoints(path)
                with self.subTest(step=step, endpoint=f"{module}:{method} {route}"):
                    self.assertIn((method, route), discovered[module])

    def test_profile_models_include_skills_education_and_experience(self):
        tree = parse(APP / "schemas" / "candidate_schema.py")
        for model in ("CandidateProfileFields", "CandidateProfileUpdate", "CandidateProfileResponse"):
            cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == model)
            fields = {n.target.id for n in cls.body
                      if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)}
            self.assertTrue({"skills", "education", "experience"} <= fields)

    def test_route_handlers_do_not_bypass_controllers(self):
        for path in sorted(ROUTES.glob("*_routes.py")):
            for node in parse(path).body:
                if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                if not any(isinstance(d, ast.Call)
                           and isinstance(d.func, ast.Attribute)
                           and isinstance(d.func.value, ast.Name)
                           and d.func.value.id == "router" for d in node.decorator_list):
                    continue
                for child in ast.walk(node):
                    if isinstance(child, ast.Attribute):
                        self.assertNotEqual(
                            child.attr, "service",
                            f"{path.name}:{node.lineno} accesses controller.service",
                        )
                    if isinstance(child, ast.Call) and isinstance(child.func, ast.Name):
                        self.assertFalse(
                            child.func.id.endswith("Service"),
                            f"{path.name}:{node.lineno} constructs a service",
                        )

    def test_no_unresolved_merge_conflicts(self):
        for path in sorted(APP.rglob("*.py")):
            for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                self.assertFalse(
                    line.startswith(("<<<<<<< ", "=======", ">>>>>>> ")),
                    f"{path}:{line_number} contains an unresolved Git conflict",
                )

    def test_company_exposes_recruitment_profile_not_employee_management(self):
        company_endpoints = route_endpoints(ROUTES / "company_routes.py")
        self.assertEqual(company_endpoints, {
            ("get", "/profile"), ("patch", "/profile"),
        })
        hr_endpoints = route_endpoints(ROUTES / "hr_routes.py")
        self.assertIn(("post", "/organizations/{tenant_id}/hr/invite"), hr_endpoints)
        self.assertIn(("post", "/hr/activate"), hr_endpoints)
        for module in (
            "controllers/company_controller.py", "services/company_service.py",
            "schemas/company_schema.py", "repositories/membership_repository.py",
        ):
            source = (APP / module).read_text(encoding="utf-8")
            self.assertNotIn("CompanyEmployee", source)
            self.assertNotIn("set_recruiter_status", source)
            self.assertNotIn("list_employees", source)

    def test_ats_uses_published_job_repository(self):
        source = (APP / "services" / "ats_service.py").read_text(encoding="utf-8")
        self.assertIn("JobSearchRepository", source)
        self.assertIn("get_published(job_id)", source)
        self.assertNotIn("self.db[CollectionName.JOBS", source)


if __name__ == "__main__":
    unittest.main()
