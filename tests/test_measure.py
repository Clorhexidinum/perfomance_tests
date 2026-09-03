import pytest

from tools.locust.measure import RequestMeta, fire_request, measured_request


def test_success_fires_one_event(locust_env, recorded_requests):
    with measured_request(locust_env.events, "GET", "/things", context={"user": 1}) as meta:
        meta.response_length = 42

    assert len(recorded_requests) == 1
    event = recorded_requests[0]
    assert event["request_type"] == "GET"
    assert event["name"] == "/things"
    assert event["response_length"] == 42
    assert event["exception"] is None
    assert event["context"] == {"user": 1}
    assert event["response_time"] >= 0


def test_exception_is_recorded_and_reraised(locust_env, recorded_requests):
    with pytest.raises(RuntimeError, match="boom"), measured_request(locust_env.events, "GET", "/x"):
        raise RuntimeError("boom")

    assert isinstance(recorded_requests[0]["exception"], RuntimeError)


def test_manual_exception_records_failure_without_raising(locust_env, recorded_requests):
    with measured_request(locust_env.events, "GET", "/x") as meta:
        meta.exception = ValueError("soft failure")

    assert isinstance(recorded_requests[0]["exception"], ValueError)


def test_fire_request_uses_prepared_meta(locust_env, recorded_requests):
    meta = RequestMeta(request_type="KAFKA", name="topic", response_length=3, response_time=12.5)

    fire_request(locust_env.events, meta)

    assert recorded_requests[0]["response_time"] == 12.5
    assert recorded_requests[0]["request_type"] == "KAFKA"
