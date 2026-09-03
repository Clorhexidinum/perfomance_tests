"""Paths of the example HTTP API served by ``mock_service.http_app``."""

from enum import StrEnum


class ExampleEndpoint(StrEnum):
    """Path templates; ``{item_id}`` is filled in by :class:`~clients.http.example_api.ExampleApi`."""

    HEALTH = "/"
    ITEMS = "/api/v1/items"
    ITEM = "/api/v1/items/{item_id}"
