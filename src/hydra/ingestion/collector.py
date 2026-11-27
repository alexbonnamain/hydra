
"""HYDRA - Hydrometeorological collection orchestrator.

Coordinate API retrieval, response validation, and snapshot storage.

Responsibilities:
- Request station data through the Defesa Civil RS API client.
- Store validated responses using the snapshot storage service.
- Return information about the completed collection.

This module does not:
- Make network requests during import.
- Schedule automatic collections.
- Modify the dashboard.
- Calculate flood risks.
"""

from pathlib import Path
from typing import Any

from hydra.ingestion.defesa_civil_client import (
    DEFAULT_TIMEOUT_SECONDS,
    fetch_station_data,
)
from hydra.ingestion.snapshot_store import (
    DEFAULT_OUTPUT_DIRECTORY,
    save_snapshot,
)


def collect_defesa_civil(
    query: str,
    *,
    output_directory: Path = DEFAULT_OUTPUT_DIRECTORY,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Collect validated station data and preserve the API response.

    The caller must provide the documented GraphQL query.

    A failed API request or invalid response is not saved as
    a successful snapshot. Existing snapshots are preserved.
    """
    response = fetch_station_data(
        query,
        timeout_seconds=timeout_seconds,
    )

    storage_result = save_snapshot(
        response,
        output_directory=output_directory,
    )

    return {
        "source": "Defesa Civil RS",
        "station_count": storage_result["station_count"],
        "collected_at_utc": storage_result["collected_at_utc"],
        "snapshot_path": storage_result["snapshot_path"],
        "metadata_path": storage_result["metadata_path"],
        "http_status": response.http_status,
        "live_request_performed": True,
    }
