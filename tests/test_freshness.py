"""
HYDRA - Automated tests for observation freshness.

Validate timestamps, observation age, freshness thresholds,
and unavailable measurements.

All tests use fixed timestamps and perform no network requests.
"""

from datetime import datetime, timedelta, timezone

import pytest

from hydra.services.freshness import check_freshness

# ============================================================
# TEST CONFIGURATION
# ============================================================

REFERENCE_TIME = datetime(
    2026,
    11,
    27,
    16,
    30,
    tzinfo=timezone.utc,
)


# ============================================================
# FRESH OBSERVATION TESTS
# ============================================================


def test_recent_observation():
    """Accept an observation received five minutes ago."""
    result = check_freshness(
        "2026-11-27T16:25:00+00:00",
        now=REFERENCE_TIME,
    )

    assert result["status"] == "fresh"
    assert result["is_fresh"] is True
    assert result["age_minutes"] == 5.0


def test_observation_at_freshness_limit():
    """Accept an observation exactly at the configured limit."""
    result = check_freshness(
        "2026-11-27T16:15:00+00:00",
        now=REFERENCE_TIME,
    )

    assert result["status"] == "fresh"
    assert result["is_fresh"] is True
    assert result["age_minutes"] == 15.0


def test_current_observation():
    """Accept an observation with the same timestamp as now."""
    result = check_freshness(
        "2026-11-27T16:30:00+00:00",
        now=REFERENCE_TIME,
    )

    assert result["status"] == "fresh"
    assert result["age_minutes"] == 0.0


# ============================================================
# STALE OBSERVATION TESTS
# ============================================================


def test_stale_observation():
    """Classify an observation older than fifteen minutes."""
    result = check_freshness(
        "2026-11-27T15:30:00+00:00",
        now=REFERENCE_TIME,
    )

    assert result["status"] == "stale"
    assert result["is_fresh"] is False
    assert result["age_minutes"] == 60.0


def test_custom_freshness_limit():
    """Allow the service to use a different age threshold."""
    result = check_freshness(
        "2026-11-27T16:00:00+00:00",
        max_age_minutes=45,
        now=REFERENCE_TIME,
    )

    assert result["status"] == "fresh"
    assert result["max_age_minutes"] == 45


# ============================================================
# INVALID TIMESTAMP TESTS
# ============================================================


def test_missing_timestamp():
    """Reject a missing observation timestamp."""
    result = check_freshness(
        None,
        now=REFERENCE_TIME,
    )

    assert result["status"] == "unavailable"
    assert result["is_fresh"] is False
    assert result["age_minutes"] is None


def test_invalid_timestamp():
    """Reject a malformed timestamp."""
    result = check_freshness(
        "invalid",
        now=REFERENCE_TIME,
    )

    assert result["status"] == "unavailable"
    assert result["age_minutes"] is None


def test_timestamp_without_timezone():
    """Reject an observation timestamp without timezone data."""
    result = check_freshness(
        "2026-11-27T16:25:00",
        now=REFERENCE_TIME,
    )

    assert result["status"] == "unavailable"
    assert result["is_fresh"] is False


def test_future_observation():
    """Reject an observation timestamp in the future."""
    result = check_freshness(
        "2026-11-27T16:40:00+00:00",
        now=REFERENCE_TIME,
    )

    assert result["status"] == "unavailable"
    assert result["age_minutes"] is None


# ============================================================
# TIMEZONE TESTS
# ============================================================


def test_brasilia_timezone():
    """Compare a Brasilia timestamp correctly with UTC."""
    result = check_freshness(
        "2026-11-27T13:25:00-03:00",
        now=REFERENCE_TIME,
    )

    assert result["status"] == "fresh"
    assert result["age_minutes"] == 5.0


# ============================================================
# CONFIGURATION TESTS
# ============================================================


def test_invalid_freshness_limit():
    """Reject zero and negative age limits."""
    with pytest.raises(ValueError):
        check_freshness(
            "2026-11-27T16:25:00+00:00",
            max_age_minutes=0,
            now=REFERENCE_TIME,
        )

    with pytest.raises(ValueError):
        check_freshness(
            "2026-11-27T16:25:00+00:00",
            max_age_minutes=-5,
            now=REFERENCE_TIME,
        )


def test_current_time_without_timezone():
    """Reject a timezone-naive current time."""
    naive_time = REFERENCE_TIME.replace(tzinfo=None)

    with pytest.raises(ValueError):
        check_freshness(
            "2026-11-27T16:25:00+00:00",
            now=naive_time,
        )


def test_utc_timezone_offset():
    """Support another valid timezone offset."""
    offset = timezone(timedelta(hours=2))

    local_time = REFERENCE_TIME.astimezone(offset)

    result = check_freshness(
        "2026-11-27T18:25:00+02:00",
        now=local_time,
    )

    assert result["status"] == "fresh"
    assert result["age_minutes"] == 5.0
