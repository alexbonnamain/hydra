
"""HYDRA - Defesa Civil RS GraphQL API client.

Provide a reusable HTTP client for the official hydrometeorological
data endpoint.

Responsibilities:
- Send a GraphQL POST request.
- Apply a network timeout.
- Validate the HTTP and JSON response.
- Reject GraphQL errors and invalid station collections.
- Preserve the original response bytes.

This module does not:
- Execute requests during import.
- Save files to disk.
- Modify existing snapshots.
- Calculate flood risks.
- Update the dashboard.
"""

import json
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_URL = (
    "https://redehidrometeorologica."
    "defesacivil.rs.gov.br/graphql"
)

DEFAULT_TIMEOUT_SECONDS = 20
MAX_RESPONSE_BYTES = 10 * 1024 * 1024


class DefesaCivilAPIError(Exception):
    """Represent a failed or invalid Defesa Civil RS API request."""


@dataclass(frozen=True)
class DefesaCivilAPIResponse:
    """Store a validated API response and its original content."""

    data: dict[str, Any]
    raw_content: bytes
    station_count: int
    http_status: int
    content_type: str | None


def validate_graphql_response(
    raw_content: bytes,
) -> tuple[dict[str, Any], int]:
    """Validate a GraphQL response and count its stations."""
    if not raw_content:
        raise DefesaCivilAPIError(
            "The API returned an empty response."
        )

    try:
        result = json.loads(raw_content)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise DefesaCivilAPIError(
            "The API response is not valid JSON."
        ) from error

    if not isinstance(result, dict):
        raise DefesaCivilAPIError(
            "The API response must contain a JSON object."
        )

    graphql_errors = result.get("errors")

    if graphql_errors:
        raise DefesaCivilAPIError(
            "The API returned GraphQL errors."
        )

    response_data = result.get("data")

    if not isinstance(response_data, dict):
        raise DefesaCivilAPIError(
            "The API response does not contain a valid data object."
        )

    tags_data = response_data.get("tags_data")

    if not isinstance(tags_data, dict):
        raise DefesaCivilAPIError(
            "The API response does not contain valid tags_data."
        )

    stations = tags_data.get("qualle_meteorologia")

    if not isinstance(stations, list):
        raise DefesaCivilAPIError(
            "The API response does not contain a station list."
        )

    if not stations:
        raise DefesaCivilAPIError(
            "The API returned an empty station list."
        )

    if not all(
        isinstance(station, dict)
        and isinstance(station.get("codigo"), str)
        and station["codigo"].strip()
        for station in stations
    ):
        raise DefesaCivilAPIError(
            "The API returned an invalid station record."
        )

    return result, len(stations)


def fetch_station_data(
    query: str,
    *,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> DefesaCivilAPIResponse:
    """Fetch and validate station data from Defesa Civil RS.

    The GraphQL query must be supplied by the caller.
    No files are written during this operation.
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError(
            "A non-empty GraphQL query is required."
        )

    if timeout_seconds <= 0:
        raise ValueError(
            "The timeout must be greater than zero."
        )

    payload = json.dumps(
        {"query": query}
    ).encode("utf-8")

    request = Request(
        API_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "HYDRA-Hydrometeorological-Client/0.1",
        },
        method="POST",
    )

    try:
        with urlopen(
            request,
            timeout=timeout_seconds,
        ) as response:
            http_status = response.status

            content_type = response.headers.get(
                "Content-Type"
            )

            raw_content = response.read(
                MAX_RESPONSE_BYTES + 1
            )

    except HTTPError as error:
        raise DefesaCivilAPIError(
            f"HTTP request failed with status {error.code}."
        ) from error

    except (URLError, TimeoutError, OSError) as error:
        raise DefesaCivilAPIError(
            "The API request failed due to a connection error."
        ) from error

    if http_status != 200:
        raise DefesaCivilAPIError(
            f"Unexpected HTTP status: {http_status}."
        )

    if len(raw_content) > MAX_RESPONSE_BYTES:
        raise DefesaCivilAPIError(
            "The API response exceeds the maximum allowed size."
        )

    data, station_count = validate_graphql_response(
        raw_content
    )

    return DefesaCivilAPIResponse(
        data=data,
        raw_content=raw_content,
        station_count=station_count,
        http_status=http_status,
        content_type=content_type,
    )
