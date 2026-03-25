from logging import Logger

from confluent_kafka.admin import AdminClient

from config import KafkaConfig


class KafkaAdminClient:
    def __init__(self, config: KafkaConfig, logger: Logger) -> None:
        self._admin = AdminClient({"bootstrap.servers": config.bootstrap_servers})
        self._logger = logger

    def create_topic(self, topic: str, num_partitions: int = 1, replication_factor: int = 1) -> None:
        from confluent_kafka.admin import NewTopic

        new_topic = NewTopic(
            topic,
            num_partitions=num_partitions,
            replication_factor=replication_factor,
        )
        futures = self._admin.create_topics([new_topic])

        for topic_name, future in futures.items():
            try:
                future.result()
                self._logger.info("Kafka topic '%s' created", topic_name)
            except Exception as error:  # noqa: BLE001
                message = str(error)
                if "TopicExistsError" in message:
                    self._logger.info("Kafka topic '%s' already exists", topic_name)
                else:
                    self._logger.error("Failed to create Kafka topic '%s': %s", topic_name, message)
