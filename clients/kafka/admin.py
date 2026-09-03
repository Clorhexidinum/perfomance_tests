"""Topic administration used by the optional ``KAFKA__ENSURE_TOPICS`` preflight."""

from __future__ import annotations

import logging
from collections.abc import Iterable

from confluent_kafka import KafkaError, KafkaException
from confluent_kafka.admin import AdminClient, NewTopic

from config import KafkaSettings

logger = logging.getLogger(__name__)


def ensure_topics(
    settings: KafkaSettings,
    topics: Iterable[str],
    *,
    num_partitions: int = 1,
    replication_factor: int = 1,
    request_timeout: float = 10.0,
) -> None:
    """Create ``topics`` if they do not exist yet; existing topics are left untouched.

    Raises:
        confluent_kafka.KafkaException: for any error other than "topic already exists".
    """
    names = sorted(set(topics))
    if not names:
        return
    admin = AdminClient(settings.to_librdkafka_config())
    requests = [NewTopic(name, num_partitions=num_partitions, replication_factor=replication_factor) for name in names]
    for name, future in admin.create_topics(requests, request_timeout=request_timeout).items():
        try:
            future.result()
        except KafkaException as exc:
            error = exc.args[0] if exc.args else None
            if isinstance(error, KafkaError) and error.code() == KafkaError.TOPIC_ALREADY_EXISTS:
                logger.info("Kafka topic %s already exists", name)
                continue
            raise
        logger.info("Created Kafka topic %s", name)
