"""Topic names used by the example Kafka scenario. Add your topics here."""

from enum import StrEnum


class ExampleTopic(StrEnum):
    """Topics of the example service."""

    INBOX = "example-service.events.inbox"
