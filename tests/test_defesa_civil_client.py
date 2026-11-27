
"""HYDRA - Defesa Civil RS API client tests.

Verify GraphQL response validation and HTTP client behavior.

All responses are synthetic or simulated.
No network requests are performed.
"""

import json
from urllib.error import HTTPError, URLError

import pytest

from hydra.ingestion import defesa_civil_client as client


def make_response(stations=None):
    """Build a synthetic GraphQL station response."""
    if stations is None:
        stations = [{"codigo": "DCRS-00054"}]

    return {
        "data": {
            "tags_data": {
                "qualle_meteorologia": stations,
            },
        },
    }


def encode_response(response):
    """Encode a response as JSON bytes."""
    return json.dumps(response).encode("utf-8")


class FakeHTTPResponse:
    """Simulate an HTTP response without using the network."""

    def __init__(
        self,
        content,
        status=200,
        content_type="application/json",
    ):
        self.content = content
        self.status = status
        self.headers = {"Content-Type": content_type}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self, size=-1):
        return self.content[:size]


def test_accept_valid_graphql_response():
    """Accept a non-empty station collection."""
    content = encode_response(make_response())

    data, count = client.validate_graphql_response(content)

    assert count == 1
    assert data["data"]["tags_data"]["qualle_meteorologia"][0][
        "codigo"
    ] == "DCRS-00054"


def test_reject_empty_response():
    """Reject empty response content."""
    with pytest.raises(client.DefesaCivilAPIError):
        client.validate_graphql_response(b"")


def test_reject_invalid_json():
    """Reject malformed JSON."""
    with pytest.raises(client.DefesaCivilAPIError):
        client.validate_graphql_response(b"not-json")


def test_reject_json_array():
    """Reject a JSON response without an object at the root."""
    with pytest.raises(client.DefesaCivilAPIError):
        client.validate_graphql_response(b"[]")


def test_reject_graphql_errors():
    """Reject responses containing GraphQL errors."""
    content = encode_response(
        {
            "errors": [{"message": "Invalid query"}],
            **make_response(),
        }
    )

    with pytest.raises(client.DefesaCivilAPIError):
        client.validate_graphql_response(content)


def test_reject_missing_data():
    """Reject responses without the GraphQL data object."""
    content = encode_response({"data": None})

    with pytest.raises(client.DefesaCivilAPIError):
        client.validate_graphql_response(content)


def test_reject_missing_tags_data():
    """Reject responses without the expected tags_data object."""
    content = encode_response({"data": {}})

    with pytest.raises(client.DefesaCivilAPIError):
        client.validate_graphql_response(content)


def test_reject_missing_station_list():
    """Reject responses without a station collection."""
    content = encode_response(
        {
            "data": {
                "tags_data": {},
            },
        }
    )

    with pytest.raises(client.DefesaCivilAPIError):
        client.validate_graphql_response(content)


def test_reject_empty_station_list():
    """Reject a response without stations."""
    content = encode_response(make_response([]))

    with pytest.raises(client.DefesaCivilAPIError):
        client.validate_graphql_response(content)


def test_reject_invalid_station():
    """Reject a station that has no valid code."""
    content = encode_response(make_response([{"codigo": None}]))

    with pytest.raises(client.DefesaCivilAPIError):
        client.validate_graphql_response(content)


def test_fetch_valid_response(monkeypatch):
    """Return structured data and preserve original bytes."""
    content = encode_response(make_response())

    def fake_urlopen(request, timeout):
        assert request.full_url == client.API_URL
        assert request.get_method() == "POST"
        assert timeout == client.DEFAULT_TIMEOUT_SECONDS

        return FakeHTTPResponse(content)

    monkeypatch.setattr(client, "urlopen", fake_urlopen)

    result = client.fetch_station_data(
        "query Tags_data { tags_data { proximaAtualizacaoEm } }"
    )

    assert result.station_count == 1
    assert result.http_status == 200
    assert result.content_type == "application/json"
    assert result.raw_content == content


def test_reject_http_error(monkeypatch):
    """Convert HTTP failures into a client-specific exception."""

    def fake_urlopen(request, timeout):
        raise HTTPError(
            client.API_URL,
            503,
            "Service Unavailable",
            {},
            None,
        )

    monkeypatch.setattr(client, "urlopen", fake_urlopen)

    with pytest.raises(client.DefesaCivilAPIError):
        client.fetch_station_data("query Test { test }")


def test_reject_connection_error(monkeypatch):
    """Convert network failures into a client-specific exception."""

    def fake_urlopen(request, timeout):
        raise URLError("Connection refused")

    monkeypatch.setattr(client, "urlopen", fake_urlopen)

    with pytest.raises(client.DefesaCivilAPIError):
        client.fetch_station_data("query Test { test }")


def test_reject_invalid_query():
    """Reject an empty GraphQL query before making a request."""
    with pytest.raises(ValueError):
        client.fetch_station_data("")


def test_reject_invalid_timeout():
    """Reject a non-positive request timeout."""
    with pytest.raises(ValueError):
        client.fetch_station_data(
            "query Test { test }",
            timeout_seconds=0,
        )


def test_reject_unexpected_http_status(monkeypatch):
    """Reject a response with an unexpected HTTP status."""

    monkeypatch.setattr(
        client,
        "urlopen",
        lambda request, timeout: FakeHTTPResponse(
            encode_response(make_response()),
            status=202,
        ),
    )

    with pytest.raises(client.DefesaCivilAPIError):
        client.fetch_station_data("query Test { test }")


def test_reject_oversized_response(monkeypatch):
    """Reject a response larger than the configured byte limit."""
    monkeypatch.setattr(
        client,
        "MAX_RESPONSE_BYTES",
        10,
    )

    monkeypatch.setattr(
        client,
        "urlopen",
        lambda request, timeout: FakeHTTPResponse(
            b"x" * 11,
        ),
    )

    with pytest.raises(client.DefesaCivilAPIError):
        client.fetch_station_data("query Test { test }")
