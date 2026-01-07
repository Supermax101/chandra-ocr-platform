"""Security utilities - API key hashing and verification."""
import hashlib
import secrets
from typing import Optional, Tuple


def generate_api_key(length: int = 32) -> Tuple[str, str, str]:
    """
    Generate a new API key.
    
    Returns:
        Tuple of (plain_key, key_hash, key_prefix)
    """
    plain_key = secrets.token_urlsafe(length)
    key_hash = hash_api_key(plain_key)
    key_prefix = plain_key[:8]
    return plain_key, key_hash, key_prefix


def hash_api_key(key: str) -> str:
    """Hash an API key using SHA-256."""
    return hashlib.sha256(key.encode()).hexdigest()


def verify_api_key(plain_key: str, key_hash: str) -> bool:
    """Verify an API key against its hash."""
    return secrets.compare_digest(hash_api_key(plain_key), key_hash)
