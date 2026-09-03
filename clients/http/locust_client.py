"""``HttpClient`` that reports every request to Locust."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

import httpx
from httpx import URL, Response

from clients.http.client import HttpClient
from tools.locust.measure import measured_request

if TYPE_CHECKING:
    from locust.event import Events


class LocustHttpClient(HttpClient):
    """Drop-in replacement for :class:`HttpClient` that measures each call.

    * ``request_type`` is the HTTP verb, ``name`` is the URL path (or the ``name=`` override);
    * 4xx/5xx responses are recorded as failures (``httpx.HTTPStatusError``) but still returned,
      like Locust's own ``HttpUser`` client, so tasks can inspect them;
    * transport errors (timeouts, connection refused) are recorded and re-raised.
    """

    def __init__(
        self,
        client: httpx.Client,
        events: Events,
        *,
        context: Callable[[], dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(client)
        self._events = events
        self._context = context or dict

    def request(self, method: str, url: URL | str, *, name: str | None = None, **kwargs: Any) -> Response:
        """Send one request and report it as ``<METHOD> <name or path>``."""
        label = name or self._default_name(url)
        with measured_request(self._events, method.upper(), label, context=self._context()) as meta:
            response = super().request(method, url, **kwargs)
            meta.response = response
            meta.response_length = len(response.content)
            if response.is_error:
                try:
                    response.raise_for_status()
                except httpx.HTTPStatusError as exc:
                    meta.exception = exc
        return response

    @staticmethod
    def _default_name(url: URL | str) -> str:
        # Path only: query strings and hosts would explode the number of stats rows.
        return httpx.URL(str(url)).path or "/"
