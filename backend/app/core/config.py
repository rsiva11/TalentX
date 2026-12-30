
"""TalentX centralized application configuration.""" 

import os
from urllib.parse import urlsplit
import ipaddress

from functools import lru_cache
from pathlib import Path
from typing import Literal

from cryptography.fernet import Fernet
from dotenv import dotenv_values
from pydantic import Field, SecretStr, model_validator
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    YamlConfigSettingsSource,
)


# ==================================================
# APPLICATION PATHS
# ==================================================

BASE_DIR = Path(__file__).resolve().parents[2]

CONFIG_DIR = BASE_DIR / "configs"

ENVIRONMENT_DIR = CONFIG_DIR / "environments"

ENVIRONMENTS = {
    "development",
    "testing",
    "staging",
    "production",
}


# ==================================================
# ENVIRONMENT RESOLUTION
# ==================================================

def resolve_environment() -> str:
    """Determine the active application environment."""

    local_env = dotenv_values(
        BASE_DIR / ".env",
        encoding="utf-8-sig",
    )

    environment = (
        os.getenv("APP_ENV")
        or local_env.get("APP_ENV")
        or "development"
    )

    environment = environment.strip().lower()

    if environment not in ENVIRONMENTS:
        raise ValueError(
            f"Unsupported environment: {environment}"
        )

    return environment


ACTIVE_ENV = resolve_environment()

ENV_FILE = (
    BASE_DIR / ".env"
    if ACTIVE_ENV == "development"
    else BASE_DIR / f".env.{ACTIVE_ENV}"
)

YAML_CONFIG_FILE = (
    ENVIRONMENT_DIR / f"{ACTIVE_ENV}.yaml"
)

if not YAML_CONFIG_FILE.is_file():
    raise FileNotFoundError(
        f"Configuration profile not found: "
        f"{YAML_CONFIG_FILE}"
    )


# ==================================================
# CENTRALIZED SETTINGS
# ==================================================

class Settings(BaseSettings):
    """Central configuration for TalentX."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8-sig",
        yaml_file=YAML_CONFIG_FILE,
        yaml_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        validate_default=True,
        hide_input_in_errors=True,
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:

        return (
            init_settings,
            env_settings,
            dotenv_settings,
            file_secret_settings,
            YamlConfigSettingsSource(settings_cls),
        )

    # ==============================================
    # APPLICATION
    # ==============================================

    app_name: str = "TalentX"
    app_version: str = "0.1.0"

    app_env: Literal[
        "development",
        "testing",
        "staging",
        "production",
    ] = "development"

    debug: bool = False

    api_v1_prefix: str = "/api/v1"

    app_host: str = "0.0.0.0"

    app_port: int = Field(
        default=8000, ge=1, le=65535
    )

    log_level: str = "INFO"

    timezone: str = "Asia/Kolkata"

    # ==============================================
    # MONGODB
    # ==============================================

    mongodb_uri: SecretStr

    mongodb_database: str = "talentx_db"

    # Optional resolver override for broken Windows/VPN DNS on SRV URIs.
    # Keep empty to respect the operating system and production DNS.
    mongodb_dns_servers: list[str] = Field(default_factory=list)

    mongodb_max_pool_size: int = Field(
        default=100, ge=1
    )

    mongodb_min_pool_size: int = Field(
        default=5, ge=0
    )

    mongodb_timeout_ms: int = Field(
        default=10000, gt=0
    )

    # ==============================================
    # REDIS
    # ==============================================

    redis_url: SecretStr = SecretStr(
        "redis://127.0.0.1:6379/0"
    )

    redis_max_connections: int = Field(
        default=50, gt=0
    )

    redis_socket_timeout: float = Field(
        default=5, gt=0
    )

    redis_cache_ttl: int = Field(
        default=3600, gt=0
    )

    redis_key_prefix: str = "talentx"

    # ==============================================
    # CELERY
    # ==============================================

    celery_broker_url: SecretStr = SecretStr(
        "redis://127.0.0.1:6379/1"
    )

    celery_result_backend: SecretStr = SecretStr(
        "redis://127.0.0.1:6379/2"
    )

    celery_task_timeout: int = Field(
        default=300, gt=0
    )

    celery_result_expires: int = Field(
        default=3600, gt=0
    )

    # ==============================================
    # AUTHENTICATION AND SECURITY
    # ==============================================

    jwt_secret_key: SecretStr

    jwt_algorithm: Literal["HS256"] = "HS256"

    access_token_expire_minutes: int = Field(
        default=30, gt=0
    )

    refresh_token_expire_days: int = Field(
        default=7, gt=0
    )

    data_encryption_key: SecretStr

    password_min_length: int = Field(
        default=12, ge=8
    )

    max_login_attempts: int = Field(
        default=5, gt=0
    )

    account_lockout_minutes: int = Field(
        default=15, gt=0
    )

    # ==============================================
    # CORS
    # ==============================================

    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:5173",
        ]
    )

    # ==============================================
    # LOCAL HUGGING FACE INFERENCE
    # ==============================================

    inference_provider: Literal["local"] = "local"

    inference_base_url: str = (
        "http://127.0.0.1:8001"
    )

    inference_device: Literal[
        "cpu", "cuda", "auto"
    ] = "cpu"

    # Default to memory-mapped 4-bit GGUF checkpoints on laptops.
    # Set "transformers" only on a machine with sufficient RAM/VRAM.
    inference_runtime: Literal["ollama", "gguf", "transformers"] = "ollama"

    # Separate local Ollama daemon avoids platform-dependent llama-cpp-python
    # wheel ISA crashes such as Windows 0xC000001D.
    ollama_base_url: str = "http://127.0.0.1:11434"

    inference_gguf_context_tokens: int = Field(default=1024, ge=512, le=2048)

    inference_gguf_threads: int = Field(default=3, ge=1, le=16)

    inference_gguf_batch_size: int = Field(default=64, ge=16, le=256)

    gguf_directory: str = "storage/models/gguf"

    hf_home: str = ".cache/huggingface"

    hf_hub_offline: bool = False

    hf_hub_disable_telemetry: bool = True

    transformers_offline: bool = False

    tokenizers_parallelism: bool = False

    # ==============================================
    # INFERENCE ENGINEERING
    # ==============================================

    inference_timeout_seconds: int = Field(
        default=120, gt=0
    )

    inference_max_retries: int = Field(
        default=3, ge=0
    )

    inference_max_concurrency: int = Field(
        default=5, gt=0
    )

    inference_cache_enabled: bool = True

    inference_cache_ttl: int = Field(
        default=3600, gt=0
    )

    inference_fallback_enabled: bool = True

    inference_max_input_chars: int = Field(default=12000, ge=256, le=100000)

    # Piper voice must be explicitly installed; no implicit voice download.
    piper_voice_path: str = "storage/models/piper/en_US-lessac-medium.onnx"

    # ==============================================
    # MULTI-AGENT ORCHESTRATION
    # ==============================================

    agent_max_iterations: int = Field(
        default=15, gt=0
    )

    agent_timeout_seconds: int = Field(
        default=180, gt=0
    )

    agent_max_handoffs: int = Field(
        default=10, ge=0
    )

    agent_max_concurrency: int = Field(
        default=5, gt=0
    )

    agent_checkpoint_enabled: bool = True

    # ==============================================
    # RECRUITMENT GUARDRAILS
    # ==============================================

    guardrails_enabled: bool = True

    pii_protection_enabled: bool = True

    prompt_injection_protection_enabled: bool = True

    bias_audit_enabled: bool = True

    human_approval_required: bool = True

    audit_logging_enabled: bool = True

    # ==============================================
    # MCP
    # ==============================================

    mcp_enabled: bool = True

    mcp_email_enabled: bool = False

    mcp_email_server_url: str = (
        "http://127.0.0.1:8002/mcp"
    )

    mcp_tool_timeout_seconds: int = Field(
        default=30, gt=0
    )

    mcp_max_tool_calls: int = Field(
        default=10, gt=0
    )

    # ==============================================
    # EMAIL SERVICE
    # ==============================================

    smtp_host: str = "smtp.gmail.com"

    smtp_port: int = Field(
        default=587, ge=1, le=65535
    )

    smtp_username: str = ""

    smtp_password: SecretStr | None = None

    smtp_from_email: str = ""

    smtp_from_name: str = "TalentX"

    smtp_use_tls: bool = True

    recruitment_email_enabled: bool = False

    email_public_base_url: str = "http://localhost:5173"

    # ==============================================
    # OTP
    # ==============================================

    otp_length: int = Field(
        default=6, ge=6, le=10
    )

    otp_expire_minutes: int = Field(
        default=5, gt=0
    )

    otp_max_attempts: int = Field(
        default=5, gt=0
    )

    # ==============================================
    # EMBEDDING AND VECTOR DATABASE
    # ==============================================

    embedding_model_id: str = (
        "BAAI/bge-small-en-v1.5"
    )

    vector_store_provider: Literal[
        "chromadb", "mongodb"
    ] = "chromadb"

    chromadb_persist_directory: str = (
        "storage/chromadb"
    )

    vector_index_name: str = "talentx_vector_index"

    # ==============================================
    # RAG
    # ==============================================

    rag_chunk_size: int = Field(
        default=384, gt=0
    )

    rag_chunk_overlap: int = Field(
        default=64, ge=0
    )

    rag_top_k: int = Field(
        default=5, gt=0
    )

    # ==============================================
    # FILE STORAGE
    # ==============================================

    upload_directory: str = "uploads"

    max_upload_size_mb: int = Field(
        default=10, gt=0
    )

    allowed_file_extensions: list[str] = Field(
        default_factory=lambda: [
            "pdf",
            "docx",
            "txt",
        ]
    )

    # ==============================================
    # RATE LIMITING
    # ==============================================

    rate_limit_enabled: bool = True

    rate_limit_requests: int = Field(
        default=100, gt=0
    )

    rate_limit_window_seconds: int = Field(
        default=60, gt=0
    )

    # ==============================================
    # OBSERVABILITY
    # ==============================================

    langsmith_tracing: bool = False

    langsmith_project: str = "TalentX"

    langsmith_api_key: SecretStr | None = None

    langfuse_public_key: str = ""

    langfuse_secret_key: SecretStr | None = None

    langfuse_host: str = (
        "https://cloud.langfuse.com"
    )

    sentry_dsn: SecretStr | None = None

    otel_enabled: bool = False

    otel_exporter_otlp_endpoint: str = (
        "http://localhost:4317"
    )

    prometheus_enabled: bool = True

    # ==============================================
    # PATH PROPERTIES
    # ==============================================

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def upload_path(self) -> Path:
        return BASE_DIR / self.upload_directory

    @property
    def model_cache_path(self) -> Path:
        return BASE_DIR / self.hf_home

    @property
    def gguf_path(self) -> Path:
        return BASE_DIR / self.gguf_directory

    @property
    def chromadb_path(self) -> Path:
        return BASE_DIR / self.chromadb_persist_directory

    @property
    def models_config_path(self) -> Path:
        return CONFIG_DIR / "models.yaml"

    @property
    def inference_config_path(self) -> Path:
        return CONFIG_DIR / "inference.yaml"

    # ==============================================
    # CONFIGURATION VALIDATION
    # ==============================================

    @model_validator(mode="after")
    def validate_configuration(self) -> "Settings":

        # Ollama needs no API key. Never send recruitment text to a
        # configurable remote or cloud Ollama endpoint.
        if self.ollama_base_url.rstrip("/") not in {
            "http://127.0.0.1:11434", "http://localhost:11434",
        }:
            raise ValueError("Ollama endpoint must be local loopback port 11434")

        if self.app_env != ACTIVE_ENV:
            raise ValueError(
                "Environment profile mismatch"
            )

        if (
            self.mongodb_min_pool_size
            > self.mongodb_max_pool_size
        ):
            raise ValueError(
                "Invalid MongoDB pool configuration"
            )

        uri = self.mongodb_uri.get_secret_value()

        for server in self.mongodb_dns_servers:
            try:
                ipaddress.ip_address(server)
            except ValueError:
                raise ValueError("MONGODB_DNS_SERVERS must contain IP addresses") from None

        if not uri.startswith(
            ("mongodb://", "mongodb+srv://")
        ):
            raise ValueError(
                "Invalid MongoDB URI"
            )

        from app.inference.model_registry import model_registry
        from app.rag.chunking import validate_chunk_settings
        validate_chunk_settings(
            self.rag_chunk_size, self.rag_chunk_overlap,
            model_registry()["bge"].max_input_tokens,
        )

        jwt_secret = self.jwt_secret_key.get_secret_value()

        if (
            len(jwt_secret) < 32
            or jwt_secret.startswith("YOUR_")
        ):
            raise ValueError(
                "A strong JWT secret is required"
            )

        try:
            Fernet(
                self.data_encryption_key
                .get_secret_value()
            )

        except (ValueError, TypeError):
            raise ValueError(
                "Invalid data encryption key"
            ) from None

        if self.app_env in {"staging", "production"}:

            if self.debug:
                raise ValueError(
                    "Debug mode is forbidden"
                )

            if "*" in self.cors_origins:
                raise ValueError(
                    "Wildcard CORS is forbidden"
                )

            safety_controls = (
                self.guardrails_enabled,
                self.pii_protection_enabled,
                self.prompt_injection_protection_enabled,
                self.bias_audit_enabled,
                self.human_approval_required,
                self.audit_logging_enabled,
            )

            if not all(safety_controls):
                raise ValueError(
                    "Recruitment safety controls "
                    "must remain enabled"
                )

        if self.mcp_email_enabled:

            if not self.mcp_enabled:
                raise ValueError(
                    "MCP must be enabled for email tools"
                )

        public_url = urlsplit(self.email_public_base_url)
        if (public_url.scheme not in {"http", "https"} or not public_url.hostname
                or public_url.username or public_url.password or public_url.query
                or public_url.fragment or public_url.path not in {"", "/"}):
            raise ValueError("EMAIL_PUBLIC_BASE_URL must be an HTTP(S) origin")
        if self.recruitment_email_enabled and not self.mcp_email_enabled:
            raise ValueError("Recruitment email requires MCP email")
        if self.mcp_email_enabled:
            if not self.smtp_use_tls:
                raise ValueError("Authenticated SMTP requires STARTTLS")
            if not all((self.smtp_username, self.smtp_from_email,
                        self.smtp_password and self.smtp_password.get_secret_value())):
                raise ValueError("SMTP credentials and sender must be configured")
            if self.app_env in {"production", "staging"} and (
                public_url.scheme != "https" or public_url.hostname in {"localhost", "127.0.0.1", "::1"}
            ):
                raise ValueError("Production email links require a public HTTPS origin")

        return self


# ==================================================
# SETTINGS SINGLETON
# ==================================================

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the shared application settings."""

    settings = Settings(app_env=ACTIVE_ENV)
    # Apply before synchronous or asynchronous PyMongo clients are constructed.
    if settings.mongodb_dns_servers and settings.mongodb_uri.get_secret_value().startswith("mongodb+srv://"):
        from app.core.mongodb_dns import configure_mongodb_dns
        configure_mongodb_dns(settings.mongodb_dns_servers)
    return settings
