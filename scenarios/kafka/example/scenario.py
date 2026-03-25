"""Шаблонный Kafka-сценарий с универсальным примерным payload."""

from logging import getLogger

from locust import task

from clients.kafka import KafkaProducerClient, LocustKafkaProducer
from clients.kafka.topics import ExampleKafkaTopic
from config import settings
from contracts.example import ExampleMessage
from factories.example_factory import generate_example_event
from tools.locust.user import LocustBaseUser
from tools.logging import configure_logging

configure_logging()


class KafkaExampleUser(LocustBaseUser):
    """Референсный Kafka-пользователь для переиспользуемого шаблона."""

    fixed_count = 2

    def on_start(self) -> None:
        logger = getLogger("kafka-example-user")
        client = KafkaProducerClient(config=settings.kafka, logger=logger)
        self._producer = LocustKafkaProducer(producer=client, logger=logger)
        self._topic = str(ExampleKafkaTopic.EXAMPLE_INBOX)

    @task
    def produce_example(self) -> None:
        """Отправить один примерный payload в Kafka."""
        message = ExampleMessage(data=[generate_example_event()])
        self._producer.produce(topic=self._topic, payload=message.model_dump_json())
