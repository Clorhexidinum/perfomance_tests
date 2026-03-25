"""Kafka-продьюсер с отправкой метрик в Locust через events.request.fire."""

import time
from logging import Logger
from typing import Any

from locust import events

from clients.kafka.producer import KafkaProducerClient


class LocustKafkaProducer:
    """Обертка Kafka-продьюсера с автоматической отправкой метрик Locust."""

    def __init__(self, producer: KafkaProducerClient, logger: Logger) -> None:
        self._producer = producer
        self._logger = logger

    def produce(self, topic: str, payload: str) -> None:
        """Отправить сообщение и записать событие запроса в Locust."""
        start_time = time.time()
        exception: Exception | None = None

        try:
            self._producer.produce(topic=topic, value=payload)
            self._producer.flush()
        except Exception as error:  # noqa: BLE001
            exception = error
        finally:
            total_time = (time.time() - start_time) * 1000.0
            fire: Any = events.request.fire
            fire(
                request_type="kafka",
                name=topic,
                response_time=total_time,
                response_length=len(payload),
                exception=exception,
            )
