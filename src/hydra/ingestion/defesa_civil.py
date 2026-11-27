"""
HYDRA - Defesa Civil RS hydrometeorological data parser.

Extract and validate station measurements from a GraphQL response.

This module:
- Preserves missing measurements as None.
- Rejects invalid numeric measurements.
- Validates provider quality flags.
- Converts observation timestamps to UTC.
- Identifies maintenance and missing readings.

This module does not make network requests or calculate flood risks.
"""

import math
from datetime import datetime, timedelta, timezone
from typing import Any

# The provider documentation specifies Brasilia local time.
# The verified 2026 readings use UTC-03:00.
BRASILIA_TIMEZONE = timezone(timedelta(hours=-3))


def get_value(record: Any) -> Any:
    """Extract a value from a provider measurement object."""
    if not isinstance(record, dict):
        return None

    return record.get("value")


def safe_number(value: Any) -> int | float | None:
    """Accept finite numeric measurements and reject invalid values."""
    if isinstance(value, bool):
        return None

    if not isinstance(value, (int, float)):
        return None

    if not math.isfinite(value):
        return None

    return value


def get_numeric_value(record: Any) -> int | float | None:
    """Extract and validate a numeric provider measurement."""
    return safe_number(get_value(record))


def get_boolean_value(record: Any) -> bool | None:
    """Accept only genuine boolean provider values."""
    value = get_value(record)

    if isinstance(value, bool):
        return value

    return None


def get_validation_flag(
    measurements: dict[str, Any],
) -> bool | None:
    """Read the provider's measurement homologation flag."""
    validation = measurements.get("homologacao") or {}

    if not isinstance(validation, dict):
        return None

    relation = validation.get("relacao") or {}

    if not isinstance(relation, dict):
        return None

    return get_boolean_value(relation.get("valido"))


def parse_timestamp(value: Any) -> str | None:
    """Convert a provider timestamp to a timezone-aware UTC string."""
    if not isinstance(value, str) or not value.strip():
        return None

    try:
        observed_at = datetime.fromisoformat(value)
    except ValueError:
        return None

    if observed_at.tzinfo is None:
        observed_at = observed_at.replace(
            tzinfo=BRASILIA_TIMEZONE
        )

    return observed_at.astimezone(timezone.utc).isoformat()


def find_station(
    response: dict[str, Any],
    station_code: str,
) -> dict[str, Any] | None:
    """Find a station by its official provider code."""
    data = response.get("data") or {}

    if not isinstance(data, dict):
        return None

    latest = data.get("tags_data") or {}

    if not isinstance(latest, dict):
        return None

    stations = latest.get("qualle_meteorologia") or []

    if not isinstance(stations, list):
        return None

    for station in stations:
        if not isinstance(station, dict):
            continue

        if station.get("codigo") == station_code:
            return station

    return None


def parse_station(
    station: dict[str, Any],
) -> dict[str, Any]:
    """Extract validated measurements and station metadata."""
    measurements = station.get("data") or {}

    if not isinstance(measurements, dict):
        measurements = {}

    river = measurements.get("rio") or {}
    rain = measurements.get("chuva") or {}

    if not isinstance(river, dict):
        river = {}

    if not isinstance(rain, dict):
        rain = {}

    rainfall = rain.get("acumulado") or {}

    if not isinstance(rainfall, dict):
        rainfall = {}

    alarms = river.get("rio_alarmes") or {}

    if not isinstance(alarms, dict):
        alarms = {}

    flood = alarms.get("inundacao") or {}

    if not isinstance(flood, dict):
        flood = {}

    resource = station.get("resource") or {}

    if not isinstance(resource, dict):
        resource = {}

    station_resource = resource.get("estacao") or {}

    if not isinstance(station_resource, dict):
        station_resource = {}

    state = station_resource.get("estado") or {}

    if not isinstance(state, dict):
        state = {}

    name = station.get("name") or {}
    position = station.get("position") or {}

    if not isinstance(name, dict):
        name = {}

    if not isinstance(position, dict):
        position = {}

    water_level = get_numeric_value(
        river.get("rio_nivel")
    )

    rainfall_1h = get_numeric_value(
        rainfall.get("h001")
    )

    rainfall_24h = get_numeric_value(
        rainfall.get("h024")
    )

    # Rainfall accumulation cannot be negative.
    if rainfall_1h is not None and rainfall_1h < 0:
        rainfall_1h = None

    if rainfall_24h is not None and rainfall_24h < 0:
        rainfall_24h = None

    river_validated = get_validation_flag(river)
    rain_validated = get_validation_flag(rain)

    maintenance = get_boolean_value(
        state.get("manutencao")
    )

    observed_at_utc = parse_timestamp(
        station.get("timestamp")
    )

    # Keep provider flags distinct from measurement availability.
    # A positive flag does not guarantee a reading exists.
    water_level_usable = (
        water_level is not None
        and river_validated is True
        and maintenance is False
        and observed_at_utc is not None
    )

    rainfall_usable = (
        rainfall_24h is not None
        and rain_validated is True
        and maintenance is False
        and observed_at_utc is not None
    )

    return {
        "station_code": station.get("codigo"),
        "station_name": name.get("general"),
        "timestamp": station.get("timestamp"),
        "observed_at_utc": observed_at_utc,
        "basin": position.get("bacia"),
        "latitude": safe_number(position.get("latitude")),
        "longitude": safe_number(position.get("longitude")),
        "water_level_m": water_level,
        "rainfall_1h_mm": rainfall_1h,
        "rainfall_24h_mm": rainfall_24h,
        "river_validated": river_validated,
        "rain_validated": rain_validated,
        "water_level_usable": water_level_usable,
        "rainfall_usable": rainfall_usable,
        "flood_threshold_active": get_boolean_value(
            flood.get("ativo")
        ),
        "flood_status_code": get_numeric_value(
            flood.get("status")
        ),
        "maintenance": maintenance,
        "source": "Defesa Civil RS",
        "data_type": "observed",
    }
