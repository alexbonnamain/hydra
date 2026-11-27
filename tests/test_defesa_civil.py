
"""
HYDRA - Automated tests for Defesa Civil RS station data.

These tests validate station extraction, measurement quality,
timestamp conversion, and missing-data handling.

All tests use synthetic fixtures and perform no network requests.
"""

from hydra.ingestion.defesa_civil import (
    find_station,
    parse_station,
    parse_timestamp,
    safe_number,
)

# ============================================================
# TEST DATA
# ============================================================


def sample_station():
    """Build a synthetic station record matching the provider schema."""
    return {
        "codigo": "DCRS-00054",
        "name": {
            "general": "Barra do Ribeiro - Lago Guaíba",
        },
        "timestamp": "2026-11-27T13:30:00.000",
        "position": {
            "bacia": "RS - Lago Guaíba",
            "latitude": -30.2945,
            "longitude": -51.2988,
        },
        "data": {
            "rio": {
                "rio_nivel": {
                    "value": 0.58,
                },
                "rio_alarmes": {
                    "inundacao": {
                        "ativo": {
                            "value": True,
                        },
                        "status": {
                            "value": 0,
                        },
                    },
                },
                "homologacao": {
                    "relacao": {
                        "valido": {
                            "value": True,
                        },
                    },
                },
            },
            "chuva": {
                "acumulado": {
                    "h001": {
                        "value": 0,
                    },
                    "h024": {
                        "value": 0,
                    },
                },
                "homologacao": {
                    "relacao": {
                        "valido": {
                            "value": True,
                        },
                    },
                },
            },
        },
        "resource": {
            "estacao": {
                "estado": {
                    "manutencao": {
                        "value": False,
                    },
                },
            },
        },
    }


def sample_response():
    """Build a synthetic GraphQL response containing one station."""
    return {
        "data": {
            "tags_data": {
                "qualle_meteorologia": [
                    sample_station(),
                ],
            },
        },
    }


# ============================================================
# STATION DISCOVERY TESTS
# ============================================================


def test_find_station():
    """Find a station by its provider identifier."""
    station = find_station(
        sample_response(),
        "DCRS-00054",
    )

    assert station is not None
    assert station["codigo"] == "DCRS-00054"


def test_find_missing_station():
    """Return None when the requested station does not exist."""
    station = find_station(
        sample_response(),
        "DCRS-99999",
    )

    assert station is None


# ============================================================
# MEASUREMENT EXTRACTION TESTS
# ============================================================


def test_parse_station():
    """Extract available measurements and provider metadata."""
    result = parse_station(sample_station())

    assert result["station_code"] == "DCRS-00054"
    assert result["station_name"] == (
        "Barra do Ribeiro - Lago Guaíba"
    )

    assert result["water_level_m"] == 0.58
    assert result["rainfall_1h_mm"] == 0
    assert result["rainfall_24h_mm"] == 0

    assert result["river_validated"] is True
    assert result["rain_validated"] is True

    assert result["flood_threshold_active"] is True
    assert result["flood_status_code"] == 0
    assert result["maintenance"] is False

    assert result["water_level_usable"] is True
    assert result["rainfall_usable"] is True

    assert result["source"] == "Defesa Civil RS"
    assert result["data_type"] == "observed"


def test_missing_water_level():
    """Preserve a missing river measurement as None."""
    station = sample_station()

    station["data"]["rio"]["rio_nivel"] = {
        "value": None,
    }

    result = parse_station(station)

    assert result["water_level_m"] is None
    assert result["water_level_usable"] is False

    assert result["rainfall_24h_mm"] == 0


def test_zero_rainfall_is_valid():
    """Keep zero rainfall as a valid observed value."""
    result = parse_station(sample_station())

    assert result["rainfall_1h_mm"] == 0
    assert result["rainfall_24h_mm"] == 0
    assert result["rainfall_usable"] is True


# ============================================================
# INVALID NUMBER TESTS
# ============================================================


def test_reject_invalid_numeric_value():
    """Reject a text value in a numeric measurement field."""
    station = sample_station()

    station["data"]["rio"]["rio_nivel"] = {
        "value": "error",
    }

    result = parse_station(station)

    assert result["water_level_m"] is None
    assert result["water_level_usable"] is False


def test_reject_negative_rainfall():
    """Reject negative rainfall accumulation."""
    station = sample_station()

    station["data"]["chuva"]["acumulado"]["h024"] = {
        "value": -10,
    }

    result = parse_station(station)

    assert result["rainfall_24h_mm"] is None
    assert result["rainfall_usable"] is False


def test_reject_non_finite_numbers():
    """Reject NaN and infinite numeric measurements."""
    assert safe_number(float("nan")) is None
    assert safe_number(float("inf")) is None
    assert safe_number(float("-inf")) is None


def test_reject_boolean_as_number():
    """Prevent booleans from becoming numeric measurements."""
    assert safe_number(True) is None
    assert safe_number(False) is None


# ============================================================
# TIMESTAMP TESTS
# ============================================================


def test_convert_brasilia_time_to_utc():
    """Convert a naive provider timestamp from UTC-03 to UTC."""
    result = parse_timestamp(
        "2026-11-27T13:30:00.000"
    )

    assert result == "2026-11-27T16:30:00+00:00"


def test_reject_invalid_timestamp():
    """Reject malformed observation timestamps."""
    assert parse_timestamp("invalid") is None
    assert parse_timestamp(None) is None
    assert parse_timestamp("") is None


# ============================================================
# PROVIDER QUALITY TESTS
# ============================================================


def test_station_under_maintenance():
    """Flag measurements as unusable during station maintenance."""
    station = sample_station()

    station["resource"]["estacao"]["estado"]["manutencao"] = {
        "value": True,
    }

    result = parse_station(station)

    assert result["maintenance"] is True
    assert result["water_level_usable"] is False
    assert result["rainfall_usable"] is False


def test_unvalidated_river_measurement():
    """Flag a water-level reading without provider homologation."""
    station = sample_station()

    station["data"]["rio"]["homologacao"]["relacao"]["valido"] = {
        "value": False,
    }

    result = parse_station(station)

    assert result["river_validated"] is False
    assert result["water_level_usable"] is False

    assert result["rain_validated"] is True
    assert result["rainfall_usable"] is True


def test_unvalidated_rainfall_measurement():
    """Flag rainfall without provider homologation."""
    station = sample_station()

    station["data"]["chuva"]["homologacao"]["relacao"]["valido"] = {
        "value": False,
    }

    result = parse_station(station)

    assert result["rain_validated"] is False
    assert result["rainfall_usable"] is False

    assert result["river_validated"] is True
    assert result["water_level_usable"] is True


def test_invalid_observation_timestamp():
    """Flag measurements with an invalid timestamp."""
    station = sample_station()

    station["timestamp"] = "invalid"

    result = parse_station(station)

    assert result["observed_at_utc"] is None
    assert result["water_level_usable"] is False
    assert result["rainfall_usable"] is False
