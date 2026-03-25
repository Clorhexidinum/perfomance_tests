from enum import StrEnum


class ExampleAPIEndpoint(StrEnum):
    CREATE_ITEM = "/api/v1/items"
    HEALTH = "/"
