"""Argon2 password hashing. Never store plaintext or reversible passwords."""
from pwdlib import PasswordHash 

_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    if not isinstance(password, str) or not 12 <= len(password) <= 1024:
        raise ValueError("Password length must be between 12 and 1024")
    return _hasher.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    if not isinstance(password, str) or not isinstance(hashed_password, str):
        return False
    try:
        return _hasher.verify(password, hashed_password)
    except (ValueError, TypeError):
        return False
