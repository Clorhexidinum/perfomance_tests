from enum import StrEnum


class ExampleKafkaTopic(StrEnum):
    EXAMPLE_INBOX = "example-service.events.inbox"


class GoodsKafkaTopic(StrEnum):
    GOODS = "goods"
