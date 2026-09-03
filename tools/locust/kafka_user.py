"""Base user and lifecycle hooks for Kafka scenarios.

One producer is shared by all virtual users of a process (a ``confluent_kafka.Producer`` owns
sockets and a background thread, so one per user would not scale). A poller greenlet serves
delivery reports while users sleep, and the queue is flushed when the test stops so the last
messages are still counted. Importing this module registers those hooks.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import ClassVar

import gevent
from locust import events
from locust.env import Environment
from locust.exception import StopTest
from locust.runners import MasterRunner, WorkerRunner

from clients.kafka.admin import ensure_topics
from clients.kafka.locust_producer import LocustKafkaProducer
from clients.kafka.producer import KafkaProducer
from config import get_settings
from tools.locust.user import LocustBaseUser

logger = logging.getLogger(__name__)

POLL_INTERVAL_SECONDS = 0.1
MIN_FLUSH_TIMEOUT_SECONDS = 5.0

_shared_producer: LocustKafkaProducer | None = None
_poller: gevent.Greenlet | None = None


def get_shared_producer(environment: Environment) -> LocustKafkaProducer:
    """Return the process-wide producer, creating it on first use."""
    global _shared_producer
    if _shared_producer is None:
        settings = get_settings().require_kafka()
        _shared_producer = LocustKafkaProducer(KafkaProducer(settings), environment.events)
    return _shared_producer


def reset_shared_producer() -> None:
    """Drop the shared producer and its poller (used at shutdown and in tests)."""
    global _shared_producer, _poller
    if _poller is not None:
        _poller.kill(block=False)
        _poller = None
    _shared_producer = None


def _poll_forever(producer: LocustKafkaProducer, interval: float) -> None:
    while True:
        producer.poll(0)
        gevent.sleep(interval)


@events.init.add_listener
def _check_kafka_settings(environment: Environment, **_: object) -> None:
    """Fail at startup, with the variable name, instead of at the first task."""
    get_settings().require_kafka()


@events.test_start.add_listener
def _on_test_start(environment: Environment, **_: object) -> None:
    global _poller
    settings = get_settings().require_kafka()
    if settings.ensure_topics and not isinstance(environment.runner, WorkerRunner):
        topics = {
            str(topic)
            for user_class in environment.user_classes
            if issubclass(user_class, KafkaBaseUser)
            for topic in user_class.topics
        }
        try:
            ensure_topics(settings, topics)
        except Exception as exc:
            environment.process_exit_code = 1
            raise StopTest(f"Kafka topic preflight failed: {exc}") from exc
    if not isinstance(environment.runner, MasterRunner):
        producer = get_shared_producer(environment)
        if _poller is None:
            _poller = gevent.spawn(_poll_forever, producer, POLL_INTERVAL_SECONDS)


@events.test_stop.add_listener
def _on_test_stop(environment: Environment, **_: object) -> None:
    global _poller
    if _poller is not None:
        _poller.kill(block=False)
        _poller = None
    if _shared_producer is not None:
        timeout = max(float(environment.stop_timeout or 0.0), MIN_FLUSH_TIMEOUT_SECONDS)
        remaining = _shared_producer.flush(timeout=timeout)
        if remaining:
            logger.warning("%d Kafka messages were still undelivered %.0fs after the test stopped", remaining, timeout)


@events.quitting.add_listener
def _on_quitting(**_: object) -> None:
    if _shared_producer is not None:
        _shared_producer.flush(timeout=MIN_FLUSH_TIMEOUT_SECONDS)
    reset_shared_producer()


class KafkaBaseUser(LocustBaseUser):
    """Virtual user that produces through the shared, measured producer."""

    abstract = True

    topics: ClassVar[Sequence[str]] = ()
    """Topics this user writes to; created on test start when ``KAFKA__ENSURE_TOPICS=true``."""

    producer: LocustKafkaProducer
    """Process-wide measured producer."""

    def __init__(self, environment: Environment) -> None:
        super().__init__(environment)
        self.producer = get_shared_producer(environment)
