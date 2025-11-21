"""Tests for security utilities."""

import pytest

from security.auth import (
    create_access_token,
    decode_access_token,
    verify_password,
    get_password_hash,
    authenticate_user,
)
from security.validation import (
    sanitize_string,
    validate_search_query,
    validate_no_sql_injection,
)


def test_password_hashing():
    """Test password hashing and verification."""
    password = "test_password"
    hashed = get_password_hash(password)

    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrong_password", hashed)


def test_jwt_token_creation():
    """Test JWT token creation and decoding."""
    data = {"sub": "user123", "username": "testuser"}
    token = create_access_token(data)

    assert token is not None
    assert isinstance(token, str)

    decoded = decode_access_token(token)
    assert decoded is not None
    assert decoded["sub"] == "user123"
    assert decoded["username"] == "testuser"


def test_jwt_token_invalid():
    """Test decoding invalid JWT token."""
    invalid_token = "invalid.token.here"
    decoded = decode_access_token(invalid_token)

    assert decoded is None


def test_sanitize_string():
    """Test string sanitization."""
    malicious = '<script>alert("XSS")</script>'
    sanitized = sanitize_string(malicious)

    assert "<script>" not in sanitized
    assert "&lt;script&gt;" in sanitized


def test_validate_search_query():
    """Test search query validation."""
    # Valid query
    valid = validate_search_query("python programming")
    assert valid == "python programming"

    # Empty query should raise error
    with pytest.raises(ValueError):
        validate_search_query("")

    # Too long query should raise error
    with pytest.raises(ValueError):
        validate_search_query("a" * 201)

    # SQL injection attempt should raise error
    with pytest.raises(ValueError):
        validate_search_query("'; DROP TABLE users; --")


def test_validate_no_sql_injection():
    """Test SQL injection detection."""
    # Safe query
    assert validate_no_sql_injection("python programming") is True

    # SQL injection patterns
    assert validate_no_sql_injection("'; DROP TABLE users; --") is False
    assert validate_no_sql_injection("SELECT * FROM users") is False
    assert validate_no_sql_injection("1' OR '1'='1") is False


def test_authenticate_user():
    """Test user authentication."""
    # Valid credentials
    user = authenticate_user("demo", "demo")
    assert user is not None
    assert user["username"] == "demo"

    # Invalid credentials
    user = authenticate_user("invalid", "invalid")
    assert user is None

    user = authenticate_user("demo", "wrong_password")
    assert user is None

