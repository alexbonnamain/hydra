"""
HYDRA - Hydrometeorological collector integration tests.

Verify coordination between API retrieval and snapshot storage.

All tests use synthetic responses and temporary directories.
No external network requests are performed.
"""

import json

import pytest

from hydra.ingestion import collector
from hydra.ingestion.defesa_civil_client import (
    DefesaCivilAPIError,
    DefesaCivilAPIResponse,
)

TEST_QUERY = """
query Tags_data {
    tags_data(clients: ["casa-militar-defesa-civil-rs"]) {
        qualle_meteorologia {
            codigo
        }
    }
}
"""


def make_api_response():
    """Create a valid synthetic GraphQL API response."""
    data = {
        "data": {
            "tags_data": {
                "qualle_meteorologia": [
                    {
                        "codigo": "DCRS-00054",
                        "timestamp": "2026-11-27T13:30:00.000",
                    },
                    {
                        "codigo": "DCRS-00033",
                        "timestamp": "2026-11-27T13:30:00.000",
                    },
                ],
            },
        },
    }

    raw_content = json.dumps(data).encode("utf-8")

    return DefesaCivilAPIResponse(
        data=data,
        raw_content=raw_content,
        station_count=2,
        http_status=200,
        content_type="application/json",
    )


def test_collector_saves_valid_response(tmp_path, monkeypatch):
    """Save a valid response through the real storage module."""
    response = make_api_response()

    def fake_fetch(query, *, timeout_seconds):
        assert query == TEST_QUERY
        assert timeout_seconds == 20
        return response

    monkeypatch.setattr(
        collector,
        "fetch_station_data",
        fake_fetch,
    )

    result = collector.collect_defesa_civil(
        TEST_QUERY,
        output_directory=tmp_path,
    )

    assert result["source"] == "Defesa Civil RS"
    assert result["station_count"] == 2
    assert result["http_status"] == 200
    assert result["live_request_performed"] is True

    assert result["snapshot_path"].is_file()
    assert result["metadata_path"].is_file()

    assert (
        result["snapshot_path"].read_bytes()
        == response.raw_content
    )

    metadata = json.loads(
        result["metadata_path"].read_text(
            encoding="utf-8"
        )
    )

    assert metadata["station_count"] == 2
    assert metadata["http_status"] == 200
    assert metadata["live_data"] is False


def test_collector_forwards_custom_timeout(
    tmp_path,
    monkeypatch,
):
    """Pass the configured timeout to the API client."""
    response = make_api_response()
    received = {}

    def fake_fetch(query, *, timeout_seconds):
        received["query"] = query
        received["timeout"] = timeout_seconds
        return response

    monkeypatch.setattr(
        collector,
        "fetch_station_data",
        fake_fetch,
    )

    collector.collect_defesa_civil(
        TEST_QUERY,
        output_directory=tmp_path,
        timeout_seconds=12,
    )

    assert received["query"] == TEST_QUERY
    assert received["timeout"] == 12


def test_collector_preserves_previous_snapshots(
    tmp_path,
    monkeypatch,
):
    """Keep earlier snapshots when a new collection succeeds."""
    response = make_api_response()

    monkeypatch.setattr(
        collector,
        "fetch_station_data",
        lambda query, *, timeout_seconds: response,
    )

    first = collector.collect_defesa_civil(
        TEST_QUERY,
        output_directory=tmp_path,
    )

    second = collector.collect_defesa_civil(
        TEST_QUERY,
        output_directory=tmp_path,
    )

    assert first["snapshot_path"] != second["snapshot_path"]

    assert first["snapshot_path"].is_file()
    assert second["snapshot_path"].is_file()

    assert first["metadata_path"].is_file()
    assert second["metadata_path"].is_file()


def test_collector_does_not_save_failed_api_request(
    tmp_path,
    monkeypatch,
):
    """Avoid creating snapshots when the API request fails."""
    def fake_fetch(query, *, timeout_seconds):
        raise DefesaCivilAPIError(
            "Simulated connection failure."
        )

    monkeypatch.setattr(
        collector,
        "fetch_station_data",
        fake_fetch,
    )

    with pytest.raises(DefesaCivilAPIError):
        collector.collect_defesa_civil(
            TEST_QUERY,
            output_directory=tmp_path,
        )

    assert list(tmp_path.iterdir()) == []


def test_collector_preserves_data_after_api_failure(
    tmp_path,
    monkeypatch,
):
    """Keep an earlier valid snapshot after a connection failure."""
    previous_snapshot = tmp_path / "previous.json"
    previous_snapshot.write_bytes(
        b'{"previous": "valid"}'
    )

    def fake_fetch(query, *, timeout_seconds):
        raise DefesaCivilAPIError(
            "Simulated API failure."
        )

    monkeypatch.setattr(
        collector,
        "fetch_station_data",
        fake_fetch,
    )

    with pytest.raises(DefesaCivilAPIError):
        collector.collect_defesa_civil(
            TEST_QUERY,
            output_directory=tmp_path,
        )

    assert previous_snapshot.read_bytes() == (
        b'{"previous": "valid"}'
    )

    assert len(list(tmp_path.iterdir())) == 1


def test_collector_propagates_storage_failure(
    tmp_path,
    monkeypatch,
):
    """Report a storage failure without hiding the exception."""
    response = make_api_response()

    monkeypatch.setattr(
        collector,
        "fetch_station_data",
        lambda query, *, timeout_seconds: response,
    )

    def fake_save(response, *, output_directory):
        raise OSError("Simulated disk failure.")

    monkeypatch.setattr(
        collector,
        "save_snapshot",
        fake_save,
    )

    with pytest.raises(
        OSError,
        match="Simulated disk failure",
    ):
        collector.collect_defesa_civil(
            TEST_QUERY,
            output_directory=tmp_path,
        )


def test_collector_rejects_invalid_response_before_storage(
    tmp_path,
    monkeypatch,
):
    """Reject an inconsistent API response without saving files."""
    response = make_api_response()

    invalid_response = DefesaCivilAPIResponse(
        data=response.data,
        raw_content=response.raw_content,
        station_count=999,
        http_status=200,
        content_type="application/json",
    )

    monkeypatch.setattr(
        collector,
        "fetch_station_data",
        lambda query, *, timeout_seconds: invalid_response,
    )

    with pytest.raises(DefesaCivilAPIError):
        collector.collect_defesa_civil(
            TEST_QUERY,
            output_directory=tmp_path,
        )

    assert list(tmp_path.iterdir()) == []
