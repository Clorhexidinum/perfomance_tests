"""HTTP-клиент с отправкой метрик запросов в Locust."""

import time
from typing import Any

from httpx import URL, QueryParams, Response
from locust import events

from clients.http.base_client import HTTPClient


class LocustHTTPClient:
    """Обертка HTTP-клиента, публикующая события запросов в Locust."""

    def __init__(self, client: HTTPClient) -> None:
        self._client = client

    def get(self, url: URL | str, params: QueryParams | None = None) -> Response:
        start_time = time.time()
        exception: Exception | None = None
        response: Response | None = None
        try:
            response = self._client.get(url=url, params=params)
            return response
        except Exception as error:  # noqa: BLE001
            exception = error
            raise
        finally:
            elapsed_ms = (time.time() - start_time) * 1000.0
            fire: Any = events.request.fire
            fire(
                request_type="http",
                name=str(url),
                response_time=elapsed_ms,
                response_length=len(response.content) if response is not None else 0,
                exception=exception,
            )

    def post(self, url: str, json: Any | None = None) -> Response:
        start_time = time.time()
        exception: Exception | None = None
        response: Response | None = None
        try:
            response = self._client.post(url=url, json=json)
            return response
        except Exception as error:  # noqa: BLE001
            exception = error
            raise
        finally:
            elapsed_ms = (time.time() - start_time) * 1000.0
            fire: Any = events.request.fire
            fire(
                request_type="http",
                name=str(url),
                response_time=elapsed_ms,
                response_length=len(response.content) if response is not None else 0,
                exception=exception,
            )
