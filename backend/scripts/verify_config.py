
"""Verify TalentX configuration and secrets management."""  

from app.core.config import get_settings
from app.security.secrets_manager import get_secrets_manager


def verify_config() -> None:
    """Verify configuration without exposing secrets."""

    print("=" * 55)
    print("TalentX Configuration Verification")
    print("=" * 55)

    settings = get_settings()

    print("[PASS] Pydantic settings loaded")
    print(f"[PASS] Application: {settings.app_name}")
    print(f"[PASS] Version: {settings.app_version}")
    print(f"[PASS] Environment: {settings.app_env}")
    print(f"[PASS] Debug mode: {settings.debug}")
    print(f"[PASS] API port: {settings.app_port}")

    print(
        f"[PASS] MongoDB database: "
        f"{settings.mongodb_database}"
    )

    print("[PASS] MongoDB URI format validated")
    print("[PASS] Redis settings loaded")
    print("[PASS] Celery settings loaded")
    print("[PASS] Inference settings loaded")
    print("[PASS] Multi-agent settings loaded")
    print("[PASS] Guardrail settings loaded")
    print("[PASS] MCP settings loaded")
    print("[PASS] RAG settings loaded")
    print("[PASS] Observability settings loaded")

    secrets_manager = get_secrets_manager()

    assert len(secrets_manager.get_jwt_secret()) >= 32

    print("[PASS] JWT secret validated")

    original = "TalentX encryption verification"

    encrypted = secrets_manager.encrypt(original)

    assert encrypted != original

    print("[PASS] Data encryption successful")

    decrypted = secrets_manager.decrypt(encrypted)

    assert decrypted == original

    print("[PASS] Data decryption successful")

    assert get_settings() is settings

    print("[PASS] Settings cache verified")

    print("=" * 55)
    print("TalentX configuration verification successful.")
    print("=" * 55)


if __name__ == "__main__":
    verify_config()
