
"""HYDRA - Hydrological data service.

Provide access to validated hydrometeorological station records.

This service:
- Reads previously saved Defesa Civil RS API responses.
- Extracts hydrological observations.
- Preserves measurement quality information.
- Classifies observation freshness.
- Distinguishes structurally usable data from current data.

This module does not perform live network requests
or calculate flood risks.
"""

import json
from pathlib import Path
from typing import Any

from hydra.ingestion.defesa_civil import find_station, parse_station
from hydra.services.freshness import check_freshness

PROJECT_ROOT = Path(__file__).resolve().parents[3]
RAW_DATA_DIRECTORY = PROJECT_ROOT / "data" / "raw" / "defesa_civil"

DEFAULT_STATION_CODE = "DCRS-00054"


def find_latest_snapshot() -> Path | None:
    """Locate the newest saved Defesa Civil RS API response."""
    if not RAW_DATA_DIRECTORY.is_dir():
        return None

    snapshots = sorted(
        RAW_DATA_DIRECTORY.glob("*.json"),
        reverse=True,
    )

    snapshots = [
        path
        for path in snapshots
        if not path.name.endswith(".metadata.json")
    ]

    return snapshots[0] if snapshots else None


def load_snapshot(file_path: Path) -> dict[str, Any]:
    """Load a saved GraphQL response from a local JSON file."""
    with file_path.open(encoding="utf-8") as file:
        response = json.load(file)

    if not isinstance(response, dict):
        raise ValueError(
            "The API snapshot must contain a JSON object."
        )

    return response


def get_station_data(
    station_code: str = DEFAULT_STATION_CODE,
    snapshot_path: Path | None = None,
) -> dict[str, Any] | None:
    """Retrieve one station and classify its observation freshness."""
    file_path = (
        snapshot_path
        if snapshot_path is not None
        else find_latest_snapshot()
    )

    if file_path is None:
        return None

    response = load_snapshot(file_path)

    station = find_station(
        response,
        station_code,
    )

    if station is None:
        return None

    result = parse_station(station)

    freshness = check_freshness(
        result["observed_at_utc"]
    )

    result["freshness_status"] = freshness["status"]
    result["age_minutes"] = freshness["age_minutes"]
    result["is_fresh"] = freshness["is_fresh"]
    result["freshness_reason"] = freshness["reason"]

    result["water_level_current"] = (
        result["water_level_usable"]
        and freshness["is_fresh"]
    )

    result["rainfall_current"] = (
        result["rainfall_usable"]
        and freshness["is_fresh"]
    )

    result["snapshot_file"] = file_path.name
    result["live_data"] = False
    result["source"] = "Defesa Civil RS"

    return result


def get_water_level(
    station_code: str = DEFAULT_STATION_CODE,
) -> dict[str, Any] | None:
    """Return water-level data with freshness and quality metadata."""
    station = get_station_data(station_code)

    if station is None:
        return None

    return {
        "station_code": station["station_code"],
        "station_name": station["station_name"],
        "basin": station["basin"],
        "water_level_m": station["water_level_m"],
        "observed_at_utc": station["observed_at_utc"],
        "validated": station["river_validated"],
        "usable": station["water_level_usable"],
        "current": station["water_level_current"],
        "freshness_status": station["freshness_status"],
        "age_minutes": station["age_minutes"],
        "is_fresh": station["is_fresh"],
        "freshness_reason": station["freshness_reason"],
        "maintenance": station["maintenance"],
        "source": station["source"],
        "live_data": station["live_data"],
        "snapshot_file": station["snapshot_file"],
    }


def get_rainfall(
    station_code: str = DEFAULT_STATION_CODE,
) -> dict[str, Any] | None:
    """Return rainfall data with freshness and quality metadata."""
    station = get_station_data(station_code)

    if station is None:
        return None

    return {
        "station_code": station["station_code"],
        "station_name": station["station_name"],
        "rainfall_1h_mm": station["rainfall_1h_mm"],
        "rainfall_24h_mm": station["rainfall_24h_mm"],
        "observed_at_utc": station["observed_at_utc"],
        "validated": station["rain_validated"],
        "usable": station["rainfall_usable"],
        "current": station["rainfall_current"],
        "freshness_status": station["freshness_status"],
        "age_minutes": station["age_minutes"],
        "is_fresh": station["is_fresh"],
        "freshness_reason": station["freshness_reason"],
        "maintenance": station["maintenance"],
        "source": station["source"],
        "live_data": station["live_data"],
        "snapshot_file": station["snapshot_file"],
    }
