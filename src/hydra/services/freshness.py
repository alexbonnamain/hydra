"""
HYDRA - Environmental observation freshness validation.

Classify observations using their timestamps and a configurable
maximum age.

This module does not perform network requests or modify data.
"""

from datetime import datetime, timedelta, timezone
from typing import Any

DEFAULT_MAX_AGE_MINUTES = 15


def check_freshness(
    observed_at_utc: Any,
    *,
    max_age_minutes: int = DEFAULT_MAX_AGE_MINUTES,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Classify an observation as fresh, stale, or unavailable."""
    if max_age_minutes <= 0:
        raise ValueError("Maximum age must be greater than zero.")

    result = {
        "status": "unavailable",
        "age_minutes": None,
        "max_age_minutes": max_age_minutes,
        "is_fresh": False,
        "reason": "Missing or invalid observation timestamp.",
    }

    if not isinstance(observed_at_utc, str):
        return result

    try:
        observed_at = datetime.fromisoformat(observed_at_utc)
    except ValueError:
        return result

    if observed_at.tzinfo is None:
        result["reason"] = "Observation timestamp has no timezone."
        return result

    if now is None:
        now = datetime.now(timezone.utc)

    if now.tzinfo is None:
        raise ValueError("Current time must include a timezone.")

    observed_at = observed_at.astimezone(timezone.utc)
    now = now.astimezone(timezone.utc)

    age = now - observed_at

    if age < timedelta(0):
        result["reason"] = "Observation timestamp is in the future."
        return result

    age_minutes = round(age.total_seconds() / 60, 2)

    result["age_minutes"] = age_minutes

    if age <= timedelta(minutes=max_age_minutes):
        result["status"] = "fresh"
        result["is_fresh"] = True
        result["reason"] = "Observation is within the freshness limit."
    else:
        result["status"] = "stale"
        result["reason"] = "Observation exceeded the freshness limit."

    return result
