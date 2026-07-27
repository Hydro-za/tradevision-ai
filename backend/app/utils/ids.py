"""Shared helpers for parsing user-supplied IDs safely."""
import uuid


def safe_uuid(value: str) -> uuid.UUID | None:
    """Parse a string as a UUID, returning None instead of raising on
    malformed input. Use this anywhere a UUID comes from a URL path
    parameter or other user-controlled input — letting `uuid.UUID()`
    raise ValueError directly turns a routine bad request into an
    unhandled 500 instead of a clean 404/401."""
    try:
        return uuid.UUID(value)
    except (ValueError, AttributeError, TypeError):
        return None
