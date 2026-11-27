"""
HYDRA - Snapshot storage tests.

Verify the safe storage of validated hydrometeorological
API responses and their collection metadata.

All tests use temporary directories and synthetic data.
No network requests are performed.
"""

import json
from datetime import datetime, timezone

import pytest

from hydra.ingestion import snapshot_store
from hydra.ingestion.defesa_civil_client import (
    DefesaCivilAPIError,
    DefesaCivilAPIResponse,
)


def make_api_response(
    *,
    stations=None,
    status=200,
):
    """Build a synthetic validated API response."""
    if stations is None:
        stations = [
            {
                "codigo": "DCRS-00054",
                "timestamp": "2026-11-27T13:30:00.000",
            },
        ]

    data = {
        "data": {
            "tags_data": {
                "qualle_meteorologia": stations,
            },
        },
    }

    raw_content = json.dumps(data).encode("utf-8")

    return DefesaCivilAPIResponse(
        data=data,
        raw_content=raw_content,
        station_count=len(stations),
        http_status=status,
        content_type="application/json",
    )


def test_save_valid_snapshot(tmp_path):
    """Save the original response and its metadata."""
    response = make_api_response()

    result = snapshot_store.save_snapshot(
        response,
        output_directory=tmp_path,
    )

    snapshot_path = result["snapshot_path"]
    metadata_path = result["metadata_path"]

    assert snapshot_path.is_file()
    assert metadata_path.is_file()

    assert snapshot_path.read_bytes() == response.raw_content
    assert result["station_count"] == 1

    metadata = json.loads(
        metadata_path.read_text(encoding="utf-8")
    )

    assert metadata["source"] == "Defesa Civil RS"
    assert metadata["http_status"] == 200
    assert metadata["station_count"] == 1
    assert metadata["response_file"] == snapshot_path.name
    assert metadata["live_data"] is False


def test_preserve_previous_snapshots(tmp_path):
    """Save new collections without overwriting earlier ones."""
    response = make_api_response()

    first = snapshot_store.save_snapshot(
        response,
        output_directory=tmp_path,
    )

    second = snapshot_store.save_snapshot(
        response,
        output_directory=tmp_path,
    )

    assert first["snapshot_path"] != second["snapshot_path"]

    assert first["snapshot_path"].is_file()
    assert second["snapshot_path"].is_file()

    assert first["snapshot_path"].read_bytes() == response.raw_content
    assert second["snapshot_path"].read_bytes() == response.raw_content

    assert len(list(tmp_path.glob("*.metadata.json"))) == 2


def test_reject_empty_station_collection(tmp_path):
    """Reject empty collections without writing any files."""
    response = make_api_response(stations=[])

    with pytest.raises(DefesaCivilAPIError):
        snapshot_store.save_snapshot(
            response,
            output_directory=tmp_path,
        )

    assert list(tmp_path.iterdir()) == []


def test_reject_inconsistent_station_count(tmp_path):
    """Reject a response with incorrect station metadata."""
    response = make_api_response()

    inconsistent = DefesaCivilAPIResponse(
        data=response.data,
        raw_content=response.raw_content,
        station_count=999,
        http_status=200,
        content_type="application/json",
    )

    with pytest.raises(DefesaCivilAPIError):
        snapshot_store.save_snapshot(
            inconsistent,
            output_directory=tmp_path,
        )

    assert list(tmp_path.iterdir()) == []


def test_reject_modified_response_data(tmp_path):
    """Reject data that differs from the original response bytes."""
    response = make_api_response()

    modified_data = {
        "data": {
            "tags_data": {
                "qualle_meteorologia": [
                    {"codigo": "DCRS-99999"},
                ],
            },
        },
    }

    inconsistent = DefesaCivilAPIResponse(
        data=modified_data,
        raw_content=response.raw_content,
        station_count=1,
        http_status=200,
        content_type="application/json",
    )

    with pytest.raises(DefesaCivilAPIError):
        snapshot_store.save_snapshot(
            inconsistent,
            output_directory=tmp_path,
        )

    assert list(tmp_path.iterdir()) == []


def test_reject_unsuccessful_http_status(tmp_path):
    """Reject a response without HTTP status 200."""
    response = make_api_response(status=503)

    with pytest.raises(DefesaCivilAPIError):
        snapshot_store.save_snapshot(
            response,
            output_directory=tmp_path,
        )

    assert list(tmp_path.iterdir()) == []


def test_reject_invalid_collection_time(tmp_path):
    """Reject a collection timestamp without timezone information."""
    response = make_api_response()

    naive_timestamp = datetime(
        2026,
        11,
        27,
        13,
        30,
    )

    with pytest.raises(ValueError):
        snapshot_store.save_snapshot(
            response,
            output_directory=tmp_path,
            collected_at=naive_timestamp,
        )

    assert list(tmp_path.iterdir()) == []


def test_convert_collection_time_to_utc(tmp_path):
    """Store collection timestamps using UTC."""
    from datetime import timedelta

    response = make_api_response()

    brasilia_timezone = timezone(timedelta(hours=-3))

    collected_at = datetime(
        2026,
        11,
        27,
        13,
        30,
        tzinfo=brasilia_timezone,
    )

    result = snapshot_store.save_snapshot(
        response,
        output_directory=tmp_path,
        collected_at=collected_at,
    )

    assert (
        result["collected_at_utc"]
        == "2026-11-27T16:30:00+00:00"
    )

    assert result["snapshot_path"].is_file()


def test_atomic_write_replaces_existing_content(tmp_path):
    """Publish complete new content through an atomic replacement."""
    destination = tmp_path / "sample.json"

    destination.write_bytes(b"original")

    snapshot_store.write_atomic(
        destination,
        b'{"status": "complete"}',
    )

    assert destination.read_bytes() == b'{"status": "complete"}'

    assert list(tmp_path.glob(".hydra_*.tmp")) == []


def test_atomic_write_cleans_up_after_failure(
    tmp_path,
    monkeypatch,
):
    """Remove temporary files when publication fails."""
    destination = tmp_path / "sample.json"

    destination.write_bytes(b"original")

    def fail_replace(source, target):
        raise OSError("Simulated storage failure")

    monkeypatch.setattr(
        snapshot_store.os,
        "replace",
        fail_replace,
    )

    with pytest.raises(OSError):
        snapshot_store.write_atomic(
            destination,
            b"new content",
        )

    assert destination.read_bytes() == b"original"
    assert list(tmp_path.glob(".hydra_*.tmp")) == []


def test_reject_wrong_response_type(tmp_path):
    """Reject objects that are not validated API responses."""
    with pytest.raises(TypeError):
        snapshot_store.save_snapshot(
            {"data": "invalid"},
            output_directory=tmp_path,
        )

    assert list(tmp_path.iterdir()) == []
