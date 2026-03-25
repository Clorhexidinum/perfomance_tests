"""Высокоуровневая обертка HTTP API для шаблонных эндпоинтов."""

from httpx import Response

from clients.http.base_client import HTTPClient
from clients.http.endpoints import ExampleAPIEndpoint
from clients.http.locust_client import LocustHTTPClient


class ExampleApiClient:
    """Пример HTTP-клиента с типизированными методами."""

    def __init__(self, client: HTTPClient | LocustHTTPClient) -> None:
        self._client = client

    def create_item(self, name: str) -> Response:
        """Создать сущность через POST-эндпоинт."""
        return self._client.post(ExampleAPIEndpoint.CREATE_ITEM, json={"name": name})

    def health(self) -> Response:
        """Вызвать health-эндпоинт."""
        return self._client.get(ExampleAPIEndpoint.HEALTH)
