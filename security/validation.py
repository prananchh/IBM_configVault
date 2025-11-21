"""Input validation and sanitization utilities."""

import html
import re
from typing import Any, Dict, List, Optional

# OWASP-style security: Input validation patterns
# These patterns help prevent injection attacks and validate user input

# SQL injection prevention: Already handled by SQLAlchemy, but these are additional checks
SQL_INJECTION_PATTERNS = [
    r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|EXECUTE|UNION)\b)",
    r"(--|;|\*|')",
]

# XSS prevention: Characters that should be escaped in HTML context
XSS_DANGEROUS_CHARS = ["<", ">", '"', "'", "&", "/", "\n", "\r"]


def sanitize_string(value: str, max_length: Optional[int] = None) -> str:
    """
    Sanitize a string input by escaping HTML and limiting length.

    Args:
        value: Input string
        max_length: Maximum allowed length

    Returns:
        Sanitized string
    """
    # HTML escape to prevent XSS
    sanitized = html.escape(value)

    # Limit length if specified
    if max_length and len(sanitized) > max_length:
        sanitized = sanitized[:max_length]

    return sanitized


def validate_no_sql_injection(value: str) -> bool:
    """
    Check if a string contains potential SQL injection patterns.

    Note: This is an additional layer of defense. SQLAlchemy parameterized
    queries already prevent SQL injection, but this helps catch malicious input early.

    Args:
        value: Input string to validate

    Returns:
        True if safe, False if potentially malicious
    """
    value_upper = value.upper()
    for pattern in SQL_INJECTION_PATTERNS:
        if re.search(pattern, value_upper, re.IGNORECASE):
            return False
    return True


def validate_search_query(query: str) -> str:
    """
    Validate and sanitize a search query.

    Args:
        query: Search query string

    Returns:
        Sanitized query

    Raises:
        ValueError: If query is invalid or potentially malicious
    """
    if not query or not query.strip():
        raise ValueError("Search query cannot be empty")

    query = query.strip()

    # Limit query length to prevent DoS
    if len(query) > 200:
        raise ValueError("Search query too long (max 200 characters)")

    # Check for SQL injection patterns (defense in depth)
    if not validate_no_sql_injection(query):
        raise ValueError("Invalid characters in search query")

    return sanitize_string(query)


def sanitize_dict(data: Dict[str, Any], max_string_length: Optional[int] = None) -> Dict[str, Any]:
    """
    Recursively sanitize all string values in a dictionary.

    Args:
        data: Dictionary to sanitize
        max_string_length: Maximum length for string values

    Returns:
        Sanitized dictionary
    """
    sanitized: Dict[str, Any] = {}

    for key, value in data.items():
        # Sanitize key
        sanitized_key = sanitize_string(str(key), max_string_length)

        # Sanitize value based on type
        if isinstance(value, str):
            sanitized[sanitized_key] = sanitize_string(value, max_string_length)
        elif isinstance(value, dict):
            sanitized[sanitized_key] = sanitize_dict(value, max_string_length)
        elif isinstance(value, list):
            sanitized[sanitized_key] = [
                sanitize_string(item, max_string_length) if isinstance(item, str) else item
                for item in value
            ]
        else:
            sanitized[sanitized_key] = value

    return sanitized


def validate_file_path(file_path: str) -> str:
    """
    Validate a file path to prevent path traversal attacks.

    Args:
        file_path: File path to validate

    Returns:
        Validated file path

    Raises:
        ValueError: If path is invalid or potentially dangerous
    """
    # Check for path traversal patterns (OWASP: Path Traversal)
    dangerous_patterns = ["../", "..\\", "~", "/etc/", "/root/", "/proc/"]

    normalized = file_path.replace("\\", "/")

    for pattern in dangerous_patterns:
        if pattern in normalized.lower():
            raise ValueError(f"Invalid file path: {file_path}")

    return file_path

