from collections.abc import Callable

import pytest
from confluent_kafka import KafkaError, KafkaException

import clients.kafka.admin as admin_module
from clients.kafka.admin import ensure_topics
from clients.kafka.locust_producer import KafkaDeliveryError, LocustKafkaProducer
from config import KafkaSettings


class FakeMessage:
    def __init__(self, latency: float | None) -> None:
        self._latency = latency

    def latency(self) -> float | None:
        return self._latency


class FakeProducer:
    """Records delivery callbacks; deliver() completes them the way librdkafka does inside poll()."""

    def __init__(self) -> None:
        self.pending: list[Callable] = []
        self.produce_error: Exception | None = None
        self.auto_deliver = True

    def produce(self, topic, value, *, key=None, headers=None, on_delivery: Callable | None = None) -> None:
        if self.produce_error is not None:
            raise self.produce_error
        assert on_delivery is not None
        self.pending.append(on_delivery)

    def poll(self, timeout: float = 0.0) -> int:
        if not self.auto_deliver:
            return 0
        served = len(self.pending)
        self.deliver()
        return served

    def deliver(self, error: KafkaError | None = None, latency: float | None = 0.0123) -> None:
        callbacks, self.pending = self.pending, []
        for callback in callbacks:
            callback(error, FakeMessage(latency))

    def flush(self, timeout: float = 30.0) -> int:
        return len(self.pending)

    def __len__(self) -> int:
        return len(self.pending)


@pytest.fixture
def fake() -> FakeProducer:
    return FakeProducer()


@pytest.fixture
def producer(fake, locust_env) -> LocustKafkaProducer:
    return LocustKafkaProducer(fake, locust_env.events)


def test_delivery_success_uses_broker_latency(producer, recorded_requests):
    producer.produce("inbox", "héllo")

    event = recorded_requests[0]
    assert event["request_type"] == "KAFKA"
    assert event["name"] == "inbox"
    assert event["response_length"] == len("héllo".encode())
    assert event["response_time"] == pytest.approx(12.3)
    assert event["exception"] is None


def test_delivery_error_is_a_failure(fake, producer, recorded_requests):
    fake.auto_deliver = False
    producer.produce("inbox", b"x")
    assert recorded_requests == []

    fake.deliver(error=KafkaError(KafkaError._MSG_TIMED_OUT), latency=None)

    assert isinstance(recorded_requests[0]["exception"], KafkaDeliveryError)
    assert "timed out" in str(recorded_requests[0]["exception"]).lower()


def test_local_error_is_reported_and_reraised(fake, producer, recorded_requests):
    fake.produce_error = BufferError("Local: Queue full")

    with pytest.raises(BufferError):
        producer.produce("inbox", b"x")

    assert isinstance(recorded_requests[0]["exception"], BufferError)


def test_name_override_and_context(producer, recorded_requests):
    producer.produce("inbox", b"x", name="inbox (batch)", context={"batch": 7})

    assert recorded_requests[0]["name"] == "inbox (batch)"
    assert recorded_requests[0]["context"] == {"batch": 7}


class _Future:
    def __init__(self, error: Exception | None = None) -> None:
        self._error = error

    def result(self):
        if self._error is not None:
            raise self._error


def _fake_admin(results: dict[str, _Future]):
    class FakeAdmin:
        def __init__(self, config) -> None:
            self.config = config

        def create_topics(self, requests, request_timeout=None):
            return {topic.topic: results[topic.topic] for topic in requests}

    return FakeAdmin


def test_ensure_topics_tolerates_existing_topics(monkeypatch: pytest.MonkeyPatch):
    already_exists = KafkaException(KafkaError(KafkaError.TOPIC_ALREADY_EXISTS))
    monkeypatch.setattr(admin_module, "AdminClient", _fake_admin({"a": _Future(already_exists), "b": _Future()}))

    ensure_topics(KafkaSettings(bootstrap_servers="x:1"), ["a", "b", "a"])


def test_ensure_topics_propagates_other_errors(monkeypatch: pytest.MonkeyPatch):
    denied = KafkaException(KafkaError(KafkaError.TOPIC_AUTHORIZATION_FAILED))
    monkeypatch.setattr(admin_module, "AdminClient", _fake_admin({"a": _Future(denied)}))

    with pytest.raises(KafkaException):
        ensure_topics(KafkaSettings(bootstrap_servers="x:1"), ["a"])
