import httpx
import pytest
from fastapi.testclient import TestClient

from clients.http import ExampleApi, HttpClient, LocustHttpClient
from mock_service.http_app import app


@pytest.fixture
def api(locust_env) -> ExampleApi:
    return ExampleApi(LocustHttpClient(TestClient(app), locust_env.events))


def test_requests_are_reported_with_verb_and_path(api, recorded_requests):
    api.health()
    api.create_item("thing")

    assert [(e["request_type"], e["name"]) for e in recorded_requests] == [("GET", "/"), ("POST", "/api/v1/items")]
    assert all(e["exception"] is None for e in recorded_requests)
    assert recorded_requests[0]["response_length"] == len(b'{"status":"ok"}')


def test_name_override_hides_identifiers(api, recorded_requests):
    api.get_item("item-42")

    assert recorded_requests[0]["name"] == "/api/v1/items/{item_id}"


def test_error_status_is_a_failure_but_response_is_returned(locust_env, recorded_requests):
    client = LocustHttpClient(TestClient(app), locust_env.events)

    response = client.post("/api/v1/items", json={"unexpected": True})

    assert response.status_code == 422
    assert isinstance(recorded_requests[0]["exception"], httpx.HTTPStatusError)


def test_transport_error_is_recorded_and_reraised(locust_env, recorded_requests):
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client = LocustHttpClient(
        httpx.Client(base_url="http://unreachable", transport=httpx.MockTransport(refuse)),
        locust_env.events,
    )

    with pytest.raises(httpx.ConnectError):
        client.get("/anything")

    assert isinstance(recorded_requests[0]["exception"], httpx.ConnectError)
    assert recorded_requests[0]["name"] == "/anything"


def test_query_string_is_not_part_of_the_name(locust_env, recorded_requests):
    LocustHttpClient(TestClient(app), locust_env.events).get("/?verbose=1")

    assert recorded_requests[0]["name"] == "/"


def test_plain_client_is_accepted_by_the_facade():
    response = ExampleApi(HttpClient(TestClient(app))).health()

    assert response.json() == {"status": "ok"}
