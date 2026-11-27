"""HYDRA - INMET source availability investigation.

Check access to an official INMET station-data page.

This script does not verify rainfall measurements.
It preserves the response and metadata for further analysis.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "data" / "raw" / "inmet"

SOURCE_URL = "https://tempo.inmet.gov.br/TabelaEstacoes/"
TIMEOUT_SECONDS = 20


def main() -> None:
    """Request the INMET page and save the response."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    checked_at = datetime.now(timezone.utc)
    timestamp = checked_at.strftime("%Y%m%dT%H%M%SZ")

    metadata = {
        "source": "INMET",
        "requested_url": SOURCE_URL,
        "checked_at_utc": checked_at.isoformat(),
        "http_status": None,
        "content_type": None,
        "final_url": None,
        "response_file": None,
        "error": None,
        "observations_verified": False,
    }

    request = Request(
        SOURCE_URL,
        headers={
            "User-Agent": "HYDRA-Source-Research/0.1",
            "Accept": "text/html,application/json,*/*",
        },
    )

    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = response.read()

            content_type = response.headers.get(
                "Content-Type",
                "application/octet-stream",
            )

            metadata["http_status"] = response.status
            metadata["content_type"] = content_type
            metadata["final_url"] = response.url

            if "application/json" in content_type.lower():
                extension = ".json"
            elif "text/html" in content_type.lower():
                extension = ".html"
            else:
                extension = ".bin"

            filename = f"{timestamp}{extension}"
            response_path = OUTPUT_DIR / filename

            response_path.write_bytes(payload)
            metadata["response_file"] = filename

    except (HTTPError, URLError, TimeoutError, OSError) as error:
        metadata["error"] = str(error)

    metadata_path = OUTPUT_DIR / f"{timestamp}.metadata.json"

    metadata_path.write_text(
        json.dumps(
            metadata,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("=" * 50)
    print("HYDRA | INMET Source Investigation")
    print("=" * 50)
    print(f"HTTP status: {metadata['http_status']}")
    print(f"Content type: {metadata['content_type']}")
    print(f"Response file: {metadata['response_file']}")
    print(f"Metadata file: {metadata_path}")

    if metadata["error"]:
        print(f"Error: {metadata['error']}")

    print("Observed rainfall measurements verified: NO")


if __name__ == "__main__":
    main()
