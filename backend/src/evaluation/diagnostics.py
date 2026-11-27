"""Shared helpers for safe diagnostic payloads."""

from typing import Any


SENSITIVE_KEY_PARTS = ("authorization", "api_key", "apikey", "secret")
SENSITIVE_TOKEN_KEYS = {"token", "access_token", "refresh_token", "id_token", "auth_token"}


def redact_diagnostic_value(value: Any, *, key: str = "") -> Any:
    """Recursively redact credentials while retaining useful request structure."""
    normalized_key = key.lower().replace("-", "_")
    if (
        any(part in normalized_key for part in SENSITIVE_KEY_PARTS)
        or normalized_key in SENSITIVE_TOKEN_KEYS
    ):
        return "[redacted]"
    if isinstance(value, dict):
        return {
            str(child_key): redact_diagnostic_value(child, key=str(child_key))
            for child_key, child in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact_diagnostic_value(item) for item in value]
    return value
