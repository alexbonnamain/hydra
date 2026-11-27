"""
HYDRA - Automated tests for the hydrological service.

Verify local snapshot discovery, JSON loading, station lookup,
and hydrological data extraction.

All tests use temporary files and synthetic data.
No network requests are performed.
"""

import json

import pytest

from hydra.services import hydrology


def sample_station():
    """Return a synthetic Defesa Civil RS station."""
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
    """Return a synthetic GraphQL response."""
    return {
        "data": {
            "tags_data": {
                "qualle_meteorologia": [
                    sample_station(),
                ],
            },
        },
    }


@pytest.fixture
def snapshot_file(tmp_path):
    """Create a temporary JSON snapshot for testing."""
    path = tmp_path / "20261127T163312Z.json"

    path.write_text(
        json.dumps(sample_response()),
        encoding="utf-8",
    )

    return path


def test_load_snapshot(snapshot_file):
    """Load a valid locally stored GraphQL response."""
    response = hydrology.load_snapshot(snapshot_file)

    assert isinstance(response, dict)
    assert "data" in response


def test_reject_invalid_snapshot(tmp_path):
    """Reject a snapshot without a JSON object at the root."""
    path = tmp_path / "invalid.json"

    path.write_text(
        json.dumps([1, 2, 3]),
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        hydrology.load_snapshot(path)


def test_find_latest_snapshot(tmp_path, monkeypatch):
    """Find the newest snapshot while ignoring metadata files."""
    older = tmp_path / "20261126T120000Z.json"
    newer = tmp_path / "20261127T163312Z.json"
    metadata = tmp_path / "20261128T120000Z.metadata.json"

    older.write_text("{}", encoding="utf-8")
    newer.write_text("{}", encoding="utf-8")
    metadata.write_text("{}", encoding="utf-8")

    monkeypatch.setattr(
        hydrology,
        "RAW_DATA_DIRECTORY",
        tmp_path,
    )

    result = hydrology.find_latest_snapshot()

    assert result == newer


def test_find_latest_snapshot_missing_directory(
    tmp_path,
    monkeypatch,
):
    """Return None if the snapshot directory does not exist."""
    missing_directory = tmp_path / "missing"

    monkeypatch.setattr(
        hydrology,
        "RAW_DATA_DIRECTORY",
        missing_directory,
    )

    assert hydrology.find_latest_snapshot() is None


def test_get_station_data(snapshot_file):
    """Extract a known station from a local snapshot."""
    station = hydrology.get_station_data(
        station_code="DCRS-00054",
        snapshot_path=snapshot_file,
    )

    assert station is not None

    assert station["station_code"] == "DCRS-00054"
    assert station["water_level_m"] == 0.58
    assert station["rainfall_24h_mm"] == 0

    assert station["water_level_usable"] is True
    assert station["rainfall_usable"] is True

    assert station["live_data"] is False
    assert station["source"] == "Defesa Civil RS"
    assert station["snapshot_file"] == snapshot_file.name


def test_get_missing_station(snapshot_file):
    """Return None when the station code is absent."""
    station = hydrology.get_station_data(
        station_code="DCRS-99999",
        snapshot_path=snapshot_file,
    )

    assert station is None


def test_get_water_level(
    tmp_path,
    monkeypatch,
):
    """Return water-level data with provenance information."""
    snapshot = tmp_path / "20261127T163312Z.json"

    snapshot.write_text(
        json.dumps(sample_response()),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        hydrology,
        "RAW_DATA_DIRECTORY",
        tmp_path,
    )

    result = hydrology.get_water_level("DCRS-00054")

    assert result is not None
    assert result["water_level_m"] == 0.58
    assert result["validated"] is True
    assert result["usable"] is True
    assert result["live_data"] is False


def test_get_rainfall(
    tmp_path,
    monkeypatch,
):
    """Return observed rainfall data without changing zero values."""
    snapshot = tmp_path / "20261127T163312Z.json"

    snapshot.write_text(
        json.dumps(sample_response()),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        hydrology,
        "RAW_DATA_DIRECTORY",
        tmp_path,
    )

    result = hydrology.get_rainfall("DCRS-00054")

    assert result is not None
    assert result["rainfall_1h_mm"] == 0
    assert result["rainfall_24h_mm"] == 0
    assert result["validated"] is True
    assert result["usable"] is True
    assert result["live_data"] is False
