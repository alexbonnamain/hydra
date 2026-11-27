
"""HYDRA - Hydrology and freshness integration tests.

Verify that measurements are classified as current only when
they are both structurally usable and sufficiently recent.

All tests use synthetic data and perform no network requests.
"""

import json

import pytest

from hydra.services import hydrology


@pytest.fixture
def station_snapshot(tmp_path, monkeypatch):
    """Create a synthetic snapshot and replace the parser output."""
    snapshot_path = tmp_path / "20261127T163312Z.json"

    response = {
        "data": {
            "tags_data": {
                "qualle_meteorologia": [
                    {"codigo": "DCRS-00054"},
                ],
            },
        },
    }

    snapshot_path.write_text(
        json.dumps(response),
        encoding="utf-8",
    )

    parsed_station = {
        "station_code": "DCRS-00054",
        "station_name": "Barra do Ribeiro - Lago Guaíba",
        "basin": "RS - Lago Guaíba",
        "water_level_m": 0.58,
        "rainfall_1h_mm": 0,
        "rainfall_24h_mm": 0,
        "observed_at_utc": "2026-11-27T16:30:00+00:00",
        "river_validated": True,
        "rain_validated": True,
        "water_level_usable": True,
        "rainfall_usable": True,
        "maintenance": False,
    }

    monkeypatch.setattr(
        hydrology,
        "parse_station",
        lambda station: parsed_station.copy(),
    )

    return snapshot_path, parsed_station


def set_freshness(monkeypatch, status):
    """Replace the time-dependent freshness check for one test."""
    is_fresh = status == "fresh"

    monkeypatch.setattr(
        hydrology,
        "check_freshness",
        lambda timestamp: {
            "status": status,
            "age_minutes": 5.0 if is_fresh else 60.0,
            "is_fresh": is_fresh,
            "reason": f"Test observation status: {status}.",
        },
    )


def test_recent_validated_measurements_are_current(
    station_snapshot,
    monkeypatch,
):
    """Accept usable measurements when the timestamp is fresh."""
    snapshot_path, _ = station_snapshot

    set_freshness(monkeypatch, "fresh")

    result = hydrology.get_station_data(
        snapshot_path=snapshot_path,
    )

    assert result is not None
    assert result["freshness_status"] == "fresh"
    assert result["water_level_current"] is True
    assert result["rainfall_current"] is True
    assert result["live_data"] is False


def test_stale_measurements_are_not_current(
    station_snapshot,
    monkeypatch,
):
    """Reject outdated measurements even when validated."""
    snapshot_path, _ = station_snapshot

    set_freshness(monkeypatch, "stale")

    result = hydrology.get_station_data(
        snapshot_path=snapshot_path,
    )

    assert result is not None
    assert result["water_level_usable"] is True
    assert result["rainfall_usable"] is True
    assert result["freshness_status"] == "stale"
    assert result["water_level_current"] is False
    assert result["rainfall_current"] is False


def test_invalid_water_level_is_not_current(
    station_snapshot,
    monkeypatch,
):
    """Reject unusable water level even when the reading is fresh."""
    snapshot_path, parsed_station = station_snapshot

    parsed_station["water_level_usable"] = False

    monkeypatch.setattr(
        hydrology,
        "parse_station",
        lambda station: parsed_station.copy(),
    )

    set_freshness(monkeypatch, "fresh")

    result = hydrology.get_station_data(
        snapshot_path=snapshot_path,
    )

    assert result is not None
    assert result["water_level_current"] is False
    assert result["rainfall_current"] is True


def test_invalid_rainfall_is_not_current(
    station_snapshot,
    monkeypatch,
):
    """Reject unusable rainfall even when the reading is fresh."""
    snapshot_path, parsed_station = station_snapshot

    parsed_station["rainfall_usable"] = False

    monkeypatch.setattr(
        hydrology,
        "parse_station",
        lambda station: parsed_station.copy(),
    )

    set_freshness(monkeypatch, "fresh")

    result = hydrology.get_station_data(
        snapshot_path=snapshot_path,
    )

    assert result is not None
    assert result["water_level_current"] is True
    assert result["rainfall_current"] is False


def test_unavailable_timestamp_is_not_current(
    station_snapshot,
    monkeypatch,
):
    """Reject measurements when freshness cannot be established."""
    snapshot_path, _ = station_snapshot

    set_freshness(monkeypatch, "unavailable")

    result = hydrology.get_station_data(
        snapshot_path=snapshot_path,
    )

    assert result is not None
    assert result["freshness_status"] == "unavailable"
    assert result["water_level_current"] is False
    assert result["rainfall_current"] is False


def test_snapshot_provenance_is_preserved(
    station_snapshot,
    monkeypatch,
):
    """Keep the source and saved-file identification."""
    snapshot_path, _ = station_snapshot

    set_freshness(monkeypatch, "stale")

    result = hydrology.get_station_data(
        snapshot_path=snapshot_path,
    )

    assert result is not None
    assert result["source"] == "Defesa Civil RS"
    assert result["live_data"] is False
    assert result["snapshot_file"] == snapshot_path.name
