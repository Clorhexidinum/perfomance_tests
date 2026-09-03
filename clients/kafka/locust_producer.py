"""Kafka producer that reports each message to Locust once the broker acknowledges it.

``produce()`` only enqueues; the measurement is completed inside the delivery callback, which
librdkafka invokes from :meth:`poll` / :meth:`flush`. Response time is the produce-to-ack
latency reported by librdkafka, ``response_length`` is the payload size, and a rejected
message becomes a :class:`KafkaDeliveryError` failure in the statistics.
"""

from __future__ import annotations

import time
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from confluent_kafka import KafkaError, KafkaException, Message

from clients.kafka.producer import KafkaProducer
from tools.locust.measure import RequestMeta, fire_request

if TYPE_CHECKING:
    from locust.event import Events


class KafkaDeliveryError(Exception):
    """The broker did not accept a message (timeout, unknown topic, authorization, ...)."""

    def __init__(self, error: KafkaError) -> None:
        super().__init__(f"{error.name()}: {error.str()}")
        self.error = error


class LocustKafkaProducer:
    """Measured facade over :class:`KafkaProducer`. Share one instance per process."""

    request_type = "KAFKA"

    def __init__(self, producer: KafkaProducer, events: Events) -> None:
        self._producer = producer
        self._events = events

    def produce(
        self,
        topic: str,
        value: bytes | str,
        *,
        key: bytes | None = None,
        headers: Mapping[str, str] | None = None,
        name: str | None = None,
        context: Mapping[str, Any] | None = None,
    ) -> None:
        """Enqueue ``value`` for ``topic``; the request event fires when delivery is confirmed.

        Local errors (queue full, invalid configuration) are reported immediately and re-raised.
        """
        payload = value.encode("utf-8") if isinstance(value, str) else value
        meta = RequestMeta(
            request_type=self.request_type,
            name=name or topic,
            response_length=len(payload),
            context=dict(context or {}),
        )
        started = time.perf_counter()

        def on_delivery(error: KafkaError | None, message: Message) -> None:
            # Runs inside poll()/flush(); an exception escaping here would surface in the caller.
            try:
                latency = message.latency()
                meta.response_time = (
                    latency * 1000.0 if latency is not None else (time.perf_counter() - started) * 1000.0
                )
                meta.response = message
                if error is not None:
                    meta.exception = KafkaDeliveryError(error)
            except Exception as exc:  # noqa: BLE001
                meta.exception = exc
            fire_request(self._events, meta)

        try:
            self._producer.produce(topic, payload, key=key, headers=headers, on_delivery=on_delivery)
        except (BufferError, KafkaException) as exc:
            meta.response_time = (time.perf_counter() - started) * 1000.0
            meta.exception = exc
            fire_request(self._events, meta)
            raise
        self._producer.poll(0)

    def poll(self, timeout: float = 0.0) -> int:
        """Serve pending delivery callbacks."""
        return self._producer.poll(timeout)

    def flush(self, timeout: float = 30.0) -> int:
        """Wait for outstanding deliveries; returns how many are still undelivered."""
        return self._producer.flush(timeout)

    def __len__(self) -> int:
        """Messages still waiting for a delivery report."""
        return len(self._producer)
