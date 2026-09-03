"""Typed facade over the example HTTP API. Replace it with your service's endpoints."""

from httpx import Response

from clients.http.client import HttpClient
from clients.http.endpoints import ExampleEndpoint


class ExampleApi:
    """Business-level calls; works with both :class:`HttpClient` and ``LocustHttpClient``."""

    def __init__(self, client: HttpClient) -> None:
        self._client = client

    def health(self) -> Response:
        """``GET /``."""
        return self._client.get(ExampleEndpoint.HEALTH)

    def create_item(self, name: str) -> Response:
        """``POST /api/v1/items``."""
        return self._client.post(ExampleEndpoint.ITEMS, json={"name": name})

    def get_item(self, item_id: str) -> Response:
        """``GET /api/v1/items/{item_id}``; reported under the path template, not the concrete id."""
        return self._client.get(ExampleEndpoint.ITEM.format(item_id=item_id), name=ExampleEndpoint.ITEM)
