"""Thin wrapper around ``httpx.Client`` shared by domain clients and seeders.

Domain clients (see :mod:`clients.http.example_api`) depend on this class, so they work
unchanged with the plain client (setup, seeding) and with :class:`~clients.http.locust_client.LocustHttpClient`
(load generation), which subclasses it.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import httpx
from httpx import URL, Response


class HttpClient:
    """Verb helpers over a configured ``httpx.Client`` (base URL, timeouts, TLS)."""

    def __init__(self, client: httpx.Client) -> None:
        self._client = client

    @property
    def raw(self) -> httpx.Client:
        """The underlying ``httpx.Client``."""
        return self._client

    def request(
        self,
        method: str,
        url: URL | str,
        *,
        name: str | None = None,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        content: bytes | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> Response:
        """Send one request.

        Args:
            method: HTTP verb.
            url: Absolute URL or a path relative to the client's base URL.
            name: Stats label for Locust (ignored here); pass a template such as
                ``"/api/v1/items/{item_id}"`` for URLs that contain identifiers.
            params: Query parameters.
            json: JSON body.
            content: Raw body.
            headers: Extra headers.
        """
        del name
        return self._client.request(method, url, params=params, json=json, content=content, headers=headers)

    def get(self, url: URL | str, **kwargs: Any) -> Response:
        """``GET`` request; keyword arguments as in :meth:`request`."""
        return self.request("GET", url, **kwargs)

    def post(self, url: URL | str, **kwargs: Any) -> Response:
        """``POST`` request; keyword arguments as in :meth:`request`."""
        return self.request("POST", url, **kwargs)

    def put(self, url: URL | str, **kwargs: Any) -> Response:
        """``PUT`` request; keyword arguments as in :meth:`request`."""
        return self.request("PUT", url, **kwargs)

    def patch(self, url: URL | str, **kwargs: Any) -> Response:
        """``PATCH`` request; keyword arguments as in :meth:`request`."""
        return self.request("PATCH", url, **kwargs)

    def delete(self, url: URL | str, **kwargs: Any) -> Response:
        """``DELETE`` request; keyword arguments as in :meth:`request`."""
        return self.request("DELETE", url, **kwargs)

    def close(self) -> None:
        """Close the underlying connection pool."""
        self._client.close()
