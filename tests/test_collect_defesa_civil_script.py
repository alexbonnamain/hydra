"""
HYDRA - Defesa Civil RS collection script tests.

Verify that the collection entry point:
- Defaults to a network-free dry run.
- Requires an explicit --live argument for collection.
- Forwards the configured request timeout.
- Reports collection failures.
- Rejects invalid timeout values.

All tests use mocks and perform no network requests.
"""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

SCRIPTS_DIRECTORY = Path(__file__).resolve().parents[1] / "scripts"
SCRIPT_PATH = SCRIPTS_DIRECTORY / "collect_defesa_civil.py"


@pytest.fixture
def collection_script(monkeypatch):
    """Load the script without executing its command-line entry point."""
    monkeypatch.syspath_prepend(str(SCRIPTS_DIRECTORY))

    spec = importlib.util.spec_from_file_location(
        "hydra_test_collection_script",
        SCRIPT_PATH,
    )

    assert spec is not None
    assert spec.loader is not None

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def run_script(monkeypatch, script: ModuleType, arguments: list[str]):
    """Execute the script with controlled command-line arguments."""
    monkeypatch.setattr(
        sys,
        "argv",
        ["collect_defesa_civil.py", *arguments],
    )

    return script.main()


def test_dry_run_does_not_call_collector(
    collection_script,
    monkeypatch,
    capsys,
):
    """Ensure default execution never starts a collection."""

    def unexpected_collection(*args, **kwargs):
        raise AssertionError(
            "Dry run must not access the API or storage."
        )

    monkeypatch.setattr(
        collection_script,
        "collect_defesa_civil",
        unexpected_collection,
    )

    result = run_script(
        monkeypatch,
        collection_script,
        [],
    )

    output = capsys.readouterr().out

    assert result == 0
    assert "DRY RUN" in output
    assert "Network request: NOT PERFORMED" in output
    assert "Snapshot storage: NOT PERFORMED" in output


def test_live_mode_calls_collector(
    collection_script,
    monkeypatch,
    capsys,
    tmp_path,
):
    """Start collection only when --live is supplied."""
    received = {}

    def fake_collection(query, *, timeout_seconds):
        received["query"] = query
        received["timeout_seconds"] = timeout_seconds

        return {
            "http_status": 200,
            "station_count": 2,
            "collected_at_utc": "2026-11-28T15:00:00+00:00",
            "snapshot_path": tmp_path / "sample.json",
            "metadata_path": tmp_path / "sample.metadata.json",
        }

    monkeypatch.setattr(
        collection_script,
        "collect_defesa_civil",
        fake_collection,
    )

    result = run_script(
        monkeypatch,
        collection_script,
        ["--live"],
    )

    output = capsys.readouterr().out

    assert result == 0
    assert received["query"] == collection_script.QUERY
    assert received["timeout_seconds"] == 20
    assert "Execution mode: LIVE" in output
    assert "Collection completed successfully." in output


def test_live_mode_forwards_custom_timeout(
    collection_script,
    monkeypatch,
    tmp_path,
):
    """Forward the timeout argument to the collector."""
    received = {}

    def fake_collection(query, *, timeout_seconds):
        received["timeout_seconds"] = timeout_seconds

        return {
            "http_status": 200,
            "station_count": 1,
            "collected_at_utc": "2026-11-28T15:00:00+00:00",
            "snapshot_path": tmp_path / "sample.json",
            "metadata_path": tmp_path / "sample.metadata.json",
        }

    monkeypatch.setattr(
        collection_script,
        "collect_defesa_civil",
        fake_collection,
    )

    result = run_script(
        monkeypatch,
        collection_script,
        ["--live", "--timeout-seconds", "12"],
    )

    assert result == 0
    assert received["timeout_seconds"] == 12


def test_live_mode_reports_connection_failure(
    collection_script,
    monkeypatch,
    capsys,
):
    """Return a failure code when the API client fails."""

    def failing_collection(query, *, timeout_seconds):
        raise collection_script.DefesaCivilAPIError(
            "Simulated connection failure."
        )

    monkeypatch.setattr(
        collection_script,
        "collect_defesa_civil",
        failing_collection,
    )

    result = run_script(
        monkeypatch,
        collection_script,
        ["--live"],
    )

    output = capsys.readouterr().out

    assert result == 1
    assert "Collection failed:" in output
    assert "No successful collection was reported." in output


def test_reject_invalid_timeout(
    collection_script,
    monkeypatch,
):
    """Reject a zero timeout before starting collection."""
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "collect_defesa_civil.py",
            "--live",
            "--timeout-seconds",
            "0",
        ],
    )

    with pytest.raises(SystemExit) as error:
        collection_script.main()

    assert error.value.code == 2


def test_reject_unknown_argument(
    collection_script,
    monkeypatch,
):
    """Reject unsupported command-line options."""
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "collect_defesa_civil.py",
            "--unsupported",
        ],
    )

    with pytest.raises(SystemExit) as error:
        collection_script.main()

    assert error.value.code == 2
