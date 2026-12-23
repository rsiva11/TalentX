"""Validate twelve-layer package ownership and middleware registration.""" 
from importlib.util import find_spec

from app.architecture import LAYERS, validate_architecture
from app.main import create_app
from app.middleware.request_id_middleware import RequestIDMiddleware
from app.middleware.security_headers_middleware import SecurityHeadersMiddleware


def main() -> None:
    validate_architecture()
    for layer in LAYERS:
        if find_spec(layer.package) is None:
            raise RuntimeError(f"Architecture package unavailable: {layer.package}")
        print(f"{layer.number:02d}. {layer.name}: {layer.package}")
    app = create_app()
    installed = {entry.cls for entry in app.user_middleware}
    assert RequestIDMiddleware in installed
    assert SecurityHeadersMiddleware in installed
    print("PASS: architecture map and request middleware")


if __name__ == "__main__":
    main()
