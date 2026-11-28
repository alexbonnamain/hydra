
"""
HYDRA - Defesa Civil RS collection entry point.

Run the hydrometeorological ingestion pipeline using the
documented GraphQL query from the investigation script.

The default execution is a dry run:
- No HTTP request is sent.
- No snapshot is written.
- Existing data remains unchanged.

A live collection requires the explicit --live argument.

This script does not update the dashboard or calculate flood risks.
"""

import argparse
import sys

from check_defesa_civil import QUERY

from hydra.ingestion.collector import collect_defesa_civil
from hydra.ingestion.defesa_civil_client import (
    DEFAULT_TIMEOUT_SECONDS,
    DefesaCivilAPIError,
)


def build_parser() -> argparse.ArgumentParser:
    """Create command-line arguments for the collection script."""
    parser = argparse.ArgumentParser(
        description=(
            "HYDRA - Collect hydrometeorological station data "
            "from Defesa Civil RS."
        )
    )

    parser.add_argument(
        "--live",
        action="store_true",
        help=(
            "Perform one real API request and save the "
            "validated response."
        ),
    )

    parser.add_argument(
        "--timeout-seconds",
        type=float,
        default=DEFAULT_TIMEOUT_SECONDS,
        help="HTTP request timeout in seconds.",
    )

    return parser


def main() -> int:
    """Run a safe dry run or one explicitly authorized collection."""
    parser = build_parser()
    args = parser.parse_args()

    if args.timeout_seconds <= 0:
        parser.error(
            "--timeout-seconds must be greater than zero."
        )

    print("=" * 60)
    print("HYDRA | Defesa Civil RS Data Collection")
    print("=" * 60)

    if not isinstance(QUERY, str) or not QUERY.strip():
        print("Error: The GraphQL query is missing.")
        return 1

    print("Source: Defesa Civil RS")
    print("GraphQL operation: Tags_data")
    print(f"Timeout: {args.timeout_seconds:g} seconds")
    print()

    if not args.live:
        print("Execution mode: DRY RUN")
        print("GraphQL query: loaded")
        print("Network request: NOT PERFORMED")
        print("Snapshot storage: NOT PERFORMED")
        print()
        print(
            "Use --live only when a real collection "
            "is explicitly intended."
        )
        return 0

    print("Execution mode: LIVE")
    print("Network request: AUTHORIZED")
    print()

    try:
        result = collect_defesa_civil(
            QUERY,
            timeout_seconds=args.timeout_seconds,
        )
    except (DefesaCivilAPIError, OSError, ValueError) as error:
        print(f"Collection failed: {error}")
        print("No successful collection was reported.")
        return 1

    print("Collection completed successfully.")
    print(f"HTTP status: {result['http_status']}")
    print(f"Station count: {result['station_count']}")
    print(f"Collected at UTC: {result['collected_at_utc']}")
    print(f"Snapshot: {result['snapshot_path']}")
    print(f"Metadata: {result['metadata_path']}")
    print()
    print("Dashboard integration: NOT PERFORMED")

    return 0


if __name__ == "__main__":
    sys.exit(main())
