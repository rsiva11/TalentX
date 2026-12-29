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
            # HTTP input belongs here; response envelopes belong to controllers.
            for node in ast.walk(endpoint):
                if isinstance(node, ast.Attribute) and node.attr == "service":
                    violations.append(f"{path.name}:{endpoint.lineno}: controller.service access")
                if (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id.endswith("Service")):
                    violations.append(f"{path.name}:{endpoint.lineno}: direct service creation")
    assert not violations, "\n".join(violations)


def test_response_envelopes_belong_to_controllers():
    """Routes delegate business results and response envelopes to controllers."""
    violations = []
    for path in API_ROOT.rglob("*.py"):
        module = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for endpoint in _endpoints(module):
            for node in ast.walk(endpoint):
                if (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == "success_response"):
                    violations.append(f"{path.name}:{endpoint.lineno}: success_response in route")
    assert not violations, "\n".join(violations)


def test_registered_route_modules_do_not_import_repositories():
    """Registered feature routes should depend on controllers, not repositories."""
    app = API_ROOT.parent
    version_router = app / "api" / "v1" / "router.py"
    tree = ast.parse(version_router.read_text(encoding="utf-8"))
    modules = {
        node.module for node in tree.body
        if isinstance(node, ast.ImportFrom) and node.module
        and node.module.startswith("app.api.v1.routes.")
    }
    violations = []
    for module in modules:
        path = app / (module.replace("app.", "").replace(".", "/") + ".py")
        route_tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(route_tree):
            if (isinstance(node, ast.ImportFrom) and node.module
                and node.module.startswith(("app.repositories.", "app.engines.",
                                            "app.security.tenant_context"))):
                violations.append(f"{path.name}: inappropriate domain import {node.module}")
        if not any(_endpoints(route_tree)):
            violations.append(f"{path.name}: registered without endpoints")
    assert not violations, "\n".join(violations)


def test_main_is_application_composition_root():
    """main.py registers the versioned API router."""
    main = API_ROOT.parent / "main.py"
    tree = ast.parse(main.read_text(encoding="utf-8"), filename=str(main))
    assert any(isinstance(node, ast.ImportFrom)
               and node.module == "app.api.v1.router"
               for node in ast.walk(tree))
    assert any(isinstance(node, ast.Call)
               and isinstance(node.func, ast.Attribute)
               and node.func.attr == "include_router"
               and any(isinstance(arg, ast.Name) and arg.id == "api_router"
                       for arg in node.args)
               for node in ast.walk(tree))


def test_controllers_do_not_bypass_services_for_persistence():
    """No controller may query MongoDB or import a repository directly."""
    controllers = API_ROOT.parent / "controllers"
    violations = []
    for path in controllers.glob("*.py"):
        module = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(module):
            if (isinstance(node, ast.ImportFrom) and node.module
                and node.module.startswith("app.repositories.")):
                violations.append(f"{path.name}: repository import {node.module}")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr in ("find_one", "insert_one", "update_one",
                                      "find_one_and_update", "delete_one", "aggregate"):
                    violations.append(f"{path.name}: database query in controller")
    assert not violations, "\n".join(violations)


def test_services_do_not_depend_on_http_controllers():
    """The service layer must not import its outer HTTP controller layer."""
    services = API_ROOT.parent / "services"
    violations = []
    for path in services.glob("*.py"):
        module = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(module):
            if (isinstance(node, ast.ImportFrom) and node.module
                and node.module.startswith("app.controllers.")):
                violations.append(f"{path.name}: controller import {node.module}")
    assert not violations, "\n".join(violations)


def test_response_models_reference_imported_or_defined_names():
    """Catch missing response schema imports before ASGI application startup."""
    violations = []
    for path in API_ROOT.rglob("*.py"):
        module = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        available = set()
        for node in module.body:
            if isinstance(node, ast.ImportFrom):
                available.update(alias.asname or alias.name for alias in node.names)
            elif isinstance(node, ast.Import):
                available.update((alias.asname or alias.name.split(".")[0])
                                 for alias in node.names)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                available.add(node.name)
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                available.update(target.id for target in targets
                                 if isinstance(target, ast.Name))
        for endpoint in _endpoints(module):
            for decorator in endpoint.decorator_list:
                if not isinstance(decorator, ast.Call):
                    continue
                for keyword in decorator.keywords:
                    if keyword.arg != "response_model":
                        continue
                    referenced = {name.id for name in ast.walk(keyword.value)
                                  if isinstance(name, ast.Name)}
                    for missing in referenced - available - {"list", "dict", "tuple", "set", "None"}:
                        violations.append(f"{path.name}:{endpoint.lineno}: missing {missing}")
    assert not violations, "\n".join(violations)


def test_active_feature_routes_do_not_import_domain_services():
    """Service construction belongs to the dependency composition module."""
    router = API_ROOT / "v1" / "router.py"
    module = ast.parse(router.read_text(encoding="utf-8"), filename=str(router))
    feature_modules = [
        node.module for node in module.body
        if isinstance(node, ast.ImportFrom) and node.module
        and node.module.startswith("app.api.v1.routes.")
    ]
    assert len(feature_modules) >= 20
    violations = []
    for module_path in feature_modules:
        path = API_ROOT.parent / (module_path.replace("app.", "").replace(".", "/") + ".py")
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if (isinstance(node, ast.ImportFrom) and node.module
                and node.module.startswith(("app.services.", "app.repositories."))):
                violations.append(f"{path.name}: direct domain import {node.module}")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id.endswith(("Service", "Repository")):
                    violations.append(f"{path.name}: constructs {node.func.id}")
    assert not violations, "\n".join(violations)


def test_controller_dependencies_wire_services_outside_routes():
    """All wired controller providers live in a dedicated transport composition root."""
    composition = API_ROOT / "v1" / "controller_dependencies.py"
    tree = ast.parse(composition.read_text(encoding="utf-8"), filename=str(composition))
    factories = [node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name.startswith("provide_")]
    assert len(factories) >= 29
    assert len({node.name for node in factories}) == len(factories)
    for node in factories:
        assert any(isinstance(child, ast.Return)
                   and isinstance(child.value, ast.Call)
                   for child in node.body), node.name


def test_composition_imports_are_at_module_top():
    """Avoid local/late imports in the shared controller composition root."""
    path = API_ROOT / "v1" / "controller_dependencies.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    body = tree.body
    first_callable = next(i for i, node in enumerate(body)
                          if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)))
    assert all(isinstance(node, (ast.Import, ast.ImportFrom))
               or (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant))
               for node in body[:first_callable])
    assert all(not isinstance(node, (ast.Import, ast.ImportFrom))
               for node in body[first_callable:])
