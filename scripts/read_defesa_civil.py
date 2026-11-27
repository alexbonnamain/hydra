"""
HYDRA - Read a saved Defesa Civil RS API response.

Use the tested hydrometeorological parser to inspect
a station from a locally stored JSON response.

This script makes no network requests.
"""

import json
from pathlib import Path

from hydra.ingestion.defesa_civil import find_station, parse_station

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "defesa_civil"
    / "20261127T163312Z.json"
)

STATION_CODE = "DCRS-00054"


def main() -> None:
    """Read and display a station's stored measurements."""
    if not DATA_FILE.is_file():
        print(f"Data file not found: {DATA_FILE}")
        return

    response = json.loads(
        DATA_FILE.read_text(encoding="utf-8")
    )

    station = find_station(
        response,
        STATION_CODE,
    )

    if station is None:
        print(f"Station not found: {STATION_CODE}")
        return

    result = parse_station(station)

    print("=" * 55)
    print("HYDRA | Hydrological Station Data")
    print("=" * 55)

    for field, value in result.items():
        print(f"{field}: {value}")

    print()
    print("Source: Saved Defesa Civil RS API response")
    print("Live request: NO")
    print("Dashboard integration: NOT PERFORMED")


if __name__ == "__main__":
    main()