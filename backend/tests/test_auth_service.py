"""Unit tests for the auth crypto layer (hashing, JWT)."""
from app.services.auth_service import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    hashed = hash_password("correct-horse-battery-staple")
    assert verify_password("correct-horse-battery-staple", hashed) is True


def test_password_hash_rejects_wrong_password():
    hashed = hash_password("correct-horse-battery-staple")
    assert verify_password("wrong-password", hashed) is False


def test_password_hash_is_salted_differently_each_time():
    h1 = hash_password("same-password")
    h2 = hash_password("same-password")
    assert h1 != h2  # bcrypt salts per-hash
    assert verify_password("same-password", h1)
    assert verify_password("same-password", h2)


def test_access_token_roundtrip():
    token = create_access_token("user-123")
    payload = decode_token(token)
    assert payload is not None
    assert payload["sub"] == "user-123"
    assert payload["type"] == "access"


def test_refresh_token_has_distinct_type():
    token = create_refresh_token("user-123")
    payload = decode_token(token)
    assert payload["type"] == "refresh"


def test_decode_token_rejects_garbage():
    assert decode_token("not-a-real-jwt") is None


def test_decode_token_rejects_tampered_token():
    token = create_access_token("user-123")
    tampered = token[:-4] + "abcd"
    assert decode_token(tampered) is None
