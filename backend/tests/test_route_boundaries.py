"""Prevent regressions from API endpoints bypassing their controller boundary.

This test only parses Python source; it does not require MongoDB or Redis.
Run from backend: python -m pytest tests/test_route_boundaries.py
"""
import ast
from pathlib import Path

API_ROOT = Path(__file__).resolve().parents[1] / "app" / "api"


def _endpoints(module: ast.AST):
    for node in ast.walk(module):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if any(
            isinstance(decorator, ast.Call)
            and isinstance(decorator.func, ast.Attribute)
            and isinstance(decorator.func.value, ast.Name)
            and decorator.func.value.id == "router"
            for decorator in node.decorator_list
        ):
            yield node


def test_routes_delegate_to_controllers():
    violations = []
    for path in API_ROOT.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for endpoint in _endpoints(tree):
            # A route can parse HTTP input and format responses, but not invoke
            # a domain service or reach through a controller to its service.
            for node in ast.walk(endpoint):
                if isinstance(node, ast.Attribute) and node.attr == "service":
                    violations.append(f"{path.name}:{endpoint.lineno}: controller.service access")
                if (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id.endswith("Service")):
                    violations.append(f"{path.name}:{endpoint.lineno}: direct service creation")
    assert not violations, "\n".join(violations)
