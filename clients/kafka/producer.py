from collections.abc import Mapping
from logging import Logger
from typing import Any

from confluent_kafka import Producer

from config import KafkaSettings


class KafkaProducerClient:
    def __init__(self, config: KafkaSettings, logger: Logger) -> None:
        self._config = config
        self._logger = logger
        self._producer = Producer(config.to_producer_config())

    def produce(self, topic: str, value: str, headers: Mapping[str, str] | None = None) -> None:
        encoded_headers: list[tuple[str, str | bytes | None]] | None = None
        if headers is not None:
            encoded_headers = [(key, str(value_)) for key, value_ in headers.items()]

        def delivery_report(err: Any, msg: Any) -> None:
            if err is not None:
                self._logger.error("Failed to deliver message to %s: %s", msg.topic(), err)
            else:
                self._logger.info("Message delivered to %s [%s]", msg.topic(), msg.partition())

        self._producer.produce(
            topic=topic,
            value=value.encode("utf-8"),
            headers=encoded_headers,
            callback=delivery_report,
        )
        self._producer.poll(0)

    def flush(self) -> None:
        self._producer.flush()
