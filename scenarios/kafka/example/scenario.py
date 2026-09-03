"""Kafka producer scenario: one JSON envelope per task iteration.

Run against the local broker::

    docker compose --profile kafka up -d kafka
    uv run locust -f scenarios/kafka/example/scenario.py --config profiles/constant_100rps_5m.conf
"""

from locust import task

from clients.kafka.topics import ExampleTopic
from factories.example import generate_example_message
from tools.locust.kafka_user import KafkaBaseUser


class KafkaExampleUser(KafkaBaseUser):
    """Produces :class:`~contracts.example.ExampleMessage` payloads to the inbox topic."""

    topics = (ExampleTopic.INBOX,)

    @task
    def produce_example(self) -> None:
        """Produce one envelope with a single event."""
        message = generate_example_message(count=1)
        self.producer.produce(ExampleTopic.INBOX, message.model_dump_json())
