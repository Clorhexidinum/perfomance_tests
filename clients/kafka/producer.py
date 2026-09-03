"""Thin wrapper over ``confluent_kafka.Producer`` configured from :class:`~config.KafkaSettings`."""

from __future__ import annotations

from collections.abc import Callable, Mapping

from confluent_kafka import KafkaError, Message, Producer

from config import KafkaSettings, LibrdkafkaConfig

DeliveryCallback = Callable[[KafkaError | None, Message], None]
"""Signature of librdkafka delivery reports: ``(error, message)``."""


class KafkaProducer:
    """Non-blocking producer; delivery reports are served by :meth:`poll` / :meth:`flush`."""

    def __init__(self, settings: KafkaSettings, *, extra_config: LibrdkafkaConfig | None = None) -> None:
        config: LibrdkafkaConfig = {**settings.to_producer_config(), **(extra_config or {})}
        self._producer = Producer(config)

    def produce(
        self,
        topic: str,
        value: bytes,
        *,
        key: bytes | None = None,
        headers: Mapping[str, str] | None = None,
        on_delivery: DeliveryCallback | None = None,
    ) -> None:
        """Enqueue one message. Raises ``BufferError`` when the local queue is full."""
        header_list: list[tuple[str, str | bytes | None]] | None = None
        if headers:
            header_list = [(name, header.encode("utf-8")) for name, header in headers.items()]
        self._producer.produce(topic, value=value, key=key, headers=header_list, on_delivery=on_delivery)

    def poll(self, timeout: float = 0.0) -> int:
        """Serve delivery callbacks; returns the number of events served."""
        return self._producer.poll(timeout)

    def flush(self, timeout: float = 30.0) -> int:
        """Block until all queued messages are delivered or ``timeout`` passes; returns messages still queued."""
        return self._producer.flush(timeout)

    def __len__(self) -> int:
        """Messages and requests waiting to be delivered."""
        return len(self._producer)
