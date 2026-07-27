"""Shared rate limiter instances."""
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import settings

limiter = Limiter(key_func=get_remote_address, default_limits=[f"{settings.RATE_LIMIT_PER_MINUTE}/minute"])


def _user_id_key(request) -> str:
    """Rate-limit key for authenticated, expensive routes (like /analyze).
    Falls back to IP if auth hasn't been resolved yet (shouldn't happen
    since this is only used on routes behind get_current_user_id, but a
    safe fallback beats a 500 if ordering ever changes)."""
    user_id = getattr(request.state, "user_id", None)
    return user_id or get_remote_address(request)


# Separate, tighter limiter for the OpenAI-backed analyze endpoint — it's
# the one route that costs real money per call, so it gets its own budget
# independent of the general per-IP limit on everything else.
analyze_limiter = Limiter(key_func=_user_id_key, default_limits=[f"{settings.ANALYZE_RATE_LIMIT_PER_MINUTE}/minute"])
