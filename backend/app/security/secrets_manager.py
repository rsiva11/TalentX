 
"""TalentX secrets and encryption management."""

from functools import lru_cache

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


class SecretsManager:
    """Manage application secrets securely."""

    def __init__(self) -> None:

        self._settings = get_settings()

        encryption_key = (
            self._settings.data_encryption_key
            .get_secret_value()
        )

        self._cipher = Fernet(
            encryption_key.encode("utf-8")
        )

    def get_jwt_secret(self) -> str:

        return (
            self._settings.jwt_secret_key
            .get_secret_value()
        )

    def get_mongodb_uri(self) -> str:

        return (
            self._settings.mongodb_uri
            .get_secret_value()
        )

    def get_redis_url(self) -> str:

        return (
            self._settings.redis_url
            .get_secret_value()
        )

    def get_smtp_password(self) -> str:

        password = self._settings.smtp_password

        if not password or not password.get_secret_value():
            raise RuntimeError(
                "SMTP password is not configured"
            )

        return password.get_secret_value()

    def encrypt(self, plaintext: str) -> str:

        return self._cipher.encrypt(
            plaintext.encode("utf-8")
        ).decode("utf-8")

    def decrypt(self, ciphertext: str) -> str:

        try:
            return self._cipher.decrypt(
                ciphertext.encode("utf-8")
            ).decode("utf-8")

        except InvalidToken:
            raise ValueError(
                "Invalid encrypted data"
            ) from None


@lru_cache(maxsize=1)
def get_secrets_manager() -> SecretsManager:

    return SecretsManager()
