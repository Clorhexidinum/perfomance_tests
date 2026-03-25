"""Шаблонный Kafka-сценарий для универсального goods payload."""

from logging import getLogger

from locust import between, task

from clients.kafka import KafkaProducerClient, LocustKafkaProducer
from clients.kafka.topics import GoodsKafkaTopic
from config import settings
from factories.goods_factory import generate_goods_message
from tools.locust.user import LocustBaseUser
from tools.logging import configure_logging

configure_logging()


class GoodsKafkaUser(LocustBaseUser):
    """Kafka-пользователь для нагрузки по topic `goods`."""

    wait_time = between(4, 6)
    _producer: LocustKafkaProducer
    _topic: str

    def on_start(self) -> None:
        logger = getLogger("goods-kafka-user")
        client = KafkaProducerClient(config=settings.kafka, logger=logger)
        self._producer = LocustKafkaProducer(producer=client, logger=logger)
        self._topic = str(GoodsKafkaTopic.GOODS)

    @task
    def produce_goods(self) -> None:
        message = generate_goods_message(count=1)
        self._producer.produce(topic=self._topic, payload=message.model_dump_json())
