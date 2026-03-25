from collections.abc import Mapping
from logging import Logger
from typing import Any

from confluent_kafka import Producer

from config import KafkaConfig


class KafkaProducerClient:
    def __init__(self, config: KafkaConfig, logger: Logger) -> None:
        self._config = config
        self._logger = logger
        producer_config: dict[str, str] = {"bootstrap.servers": self._config.bootstrap_servers}
        if self._config.security_protocol != "PLAINTEXT":
            producer_config["security.protocol"] = self._config.security_protocol
        if self._config.sasl_mechanism:
            producer_config["sasl.mechanism"] = self._config.sasl_mechanism
            producer_config["sasl.username"] = self._config.sasl_username
            producer_config["sasl.password"] = self._config.sasl_password
        self._producer = Producer(producer_config)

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
