 
"""Verify TalentX environment configuration profiles."""

from pathlib import Path

import yaml

from app.core.config import (
    ACTIVE_ENV,
    ENV_FILE,
    YAML_CONFIG_FILE,
    Settings,
    get_settings,
)


BASE_DIR = Path(__file__).resolve().parents[1]

ENVIRONMENT_DIR = (
    BASE_DIR / "configs" / "environments"
)

ENVIRONMENTS = (
    "development",
    "testing",
    "staging",
    "production",
)


def verify_yaml_profiles() -> None:
    """Verify all YAML configuration profiles."""

    database_names = set()
    redis_prefixes = set()

    for environment in ENVIRONMENTS:
        path = ENVIRONMENT_DIR / f"{environment}.yaml"

        if not path.is_file():
            raise FileNotFoundError(path)

        with path.open("r", encoding="utf-8-sig") as file:
            config = yaml.safe_load(file)

        assert isinstance(config, dict)

        assert config["app_env"] == environment

        unknown_fields = (
            set(config) - set(Settings.model_fields)
        )

        assert not unknown_fields, (
            f"Unknown configuration fields: {unknown_fields}"
        )

        database_name = config["mongodb_database"]
        redis_prefix = config["redis_key_prefix"]

        assert database_name not in database_names
        assert redis_prefix not in redis_prefixes

        database_names.add(database_name)
        redis_prefixes.add(redis_prefix)

        if environment in {"staging", "production"}:
            assert config["debug"] is False
            assert config["guardrails_enabled"] is True
            assert config["human_approval_required"] is True
            assert config["audit_logging_enabled"] is True

        if environment == "testing":
            assert config["mcp_email_enabled"] is False

        print(
            f"[PASS] {environment.capitalize()} "
            "YAML profile verified"
        )

    print("[PASS] Unique database names")
    print("[PASS] Unique Redis key prefixes")


def verify_active_environment() -> None:
    """Verify the active application configuration."""

    settings = get_settings()

    assert settings.app_env == ACTIVE_ENV

    print(f"[PASS] Active environment: {ACTIVE_ENV}")
    print(f"[PASS] Environment file: {ENV_FILE.name}")
    print(f"[PASS] YAML profile: {YAML_CONFIG_FILE.name}")
    print(f"[PASS] Debug mode: {settings.debug}")
    print(f"[PASS] Logging level: {settings.log_level}")

    print(
        f"[PASS] MongoDB database: "
        f"{settings.mongodb_database}"
    )

    print(
        f"[PASS] Redis namespace: "
        f"{settings.redis_key_prefix}"
    )

    print(
        f"[PASS] Inference device: "
        f"{settings.inference_device}"
    )

    print("[PASS] Centralized settings loaded")


def main() -> None:
    print("=" * 55)
    print("TalentX Environment Verification")
    print("=" * 55)

    verify_yaml_profiles()
    verify_active_environment()

    print("=" * 55)
    print("TalentX environment verification successful.")
    print("=" * 55)


if __name__ == "__main__":
    main()
