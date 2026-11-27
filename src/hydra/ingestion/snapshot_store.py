
"""HYDRA - Safe storage for hydrometeorological API snapshots.

Store validated API responses with unique filenames and metadata.

Responsibilities:
- Validate data before writing.
- Preserve the original response bytes.
- Create a unique filename for each collection.
- Write files atomically to avoid incomplete snapshots.
- Preserve previously saved snapshots.

This module does not perform network requests or update the dashboard.
"""

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from hydra.ingestion.defesa_civil_client import (
    DefesaCivilAPIError,
    DefesaCivilAPIResponse,
    validate_graphql_response,
)

PROJECT_ROOT = Path(__file__).resolve().parents[3]

DEFAULT_OUTPUT_DIRECTORY = (
    PROJECT_ROOT / "data" / "raw" / "defesa_civil"
)


def write_atomic(
    destination: Path,
    content: bytes,
) -> None:
    """Write bytes using a temporary file and an atomic rename."""
    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=destination.parent,
            prefix=".hydra_",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(content)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        os.replace(
            temporary_path,
            destination,
        )

    finally:
        if (
            temporary_path is not None
            and temporary_path.exists()
        ):
            temporary_path.unlink()


def save_snapshot(
    response: DefesaCivilAPIResponse,
    *,
    output_directory: Path = DEFAULT_OUTPUT_DIRECTORY,
    collected_at: datetime | None = None,
) -> dict[str, Any]:
    """Save a validated API response and collection metadata."""
    if not isinstance(response, DefesaCivilAPIResponse):
        raise TypeError(
            "Expected a DefesaCivilAPIResponse instance."
        )

    validated_data, station_count = validate_graphql_response(
        response.raw_content
    )

    if validated_data != response.data:
        raise DefesaCivilAPIError(
            "Response data does not match its original content."
        )

    if station_count != response.station_count:
        raise DefesaCivilAPIError(
            "Station count does not match the validated response."
        )

    if response.http_status != 200:
        raise DefesaCivilAPIError(
            "Only successful HTTP responses can be stored."
        )

    if collected_at is None:
        collected_at = datetime.now(timezone.utc)

    if collected_at.tzinfo is None:
        raise ValueError(
            "Collection time must include a timezone."
        )

    collected_at = collected_at.astimezone(timezone.utc)

    timestamp = collected_at.strftime(
        "%Y%m%dT%H%M%S%fZ"
    )

    unique_id = uuid4().hex
    file_stem = f"{timestamp}_{unique_id}"

    snapshot_path = output_directory / f"{file_stem}.json"
    metadata_path = (
        output_directory / f"{file_stem}.metadata.json"
    )

    metadata = {
        "source": "Defesa Civil RS",
        "endpoint": (
            "https://redehidrometeorologica."
            "defesacivil.rs.gov.br/graphql"
        ),
        "collected_at_utc": collected_at.isoformat(),
        "http_status": response.http_status,
        "content_type": response.content_type,
        "station_count": station_count,
        "response_file": snapshot_path.name,
        "storage_format": "raw_graphql_json",
        "live_data": False,
    }

    metadata_content = json.dumps(
        metadata,
        indent=2,
        ensure_ascii=False,
    ).encode("utf-8")

    # Write metadata first. The snapshot is published last,
    # so the reader does not discover a partial response.
    write_atomic(
        metadata_path,
        metadata_content,
    )

    write_atomic(
        snapshot_path,
        response.raw_content,
    )

    return {
        "snapshot_path": snapshot_path,
        "metadata_path": metadata_path,
        "station_count": station_count,
        "collected_at_utc": collected_at.isoformat(),
    }
