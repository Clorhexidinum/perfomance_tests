"""Base user for HTTP scenarios."""

from __future__ import annotations

import httpx
from locust.env import Environment
from locust.exception import LocustError

from clients.http.locust_client import LocustHttpClient
from config import get_settings
from tools.locust.user import LocustBaseUser


class HttpBaseUser(LocustBaseUser):
    """Owns one ``httpx.Client`` per virtual user, wrapped in :class:`LocustHttpClient`.

    The base URL is Locust's ``--host`` (``host =`` in ``locust.conf`` or ``LOCUST_HOST``);
    timeouts and TLS verification come from ``HTTP__*`` settings.
    """

    abstract = True

    http: LocustHttpClient
    """Measured HTTP client; wrap it in your domain facade (e.g. ``ExampleApi(self.http)``)."""

    def __init__(self, environment: Environment) -> None:
        super().__init__(environment)
        if self.host is None:
            raise LocustError("You must specify the target with --host (or host= in locust.conf, or LOCUST_HOST)")
        settings = get_settings().http
        self._httpx = httpx.Client(
            base_url=self.host,
            timeout=httpx.Timeout(settings.timeout),
            verify=settings.verify_ssl,
        )
        self.http = LocustHttpClient(self._httpx, environment.events, context=self.context)

    def on_stop(self) -> None:
        """Release the connection pool."""
        self._httpx.close()
