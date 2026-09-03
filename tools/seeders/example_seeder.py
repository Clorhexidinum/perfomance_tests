"""Prepare data before the load starts (``test_start`` listener).

Seeding uses the plain :class:`HttpClient` on purpose, so setup traffic never shows up in
the load statistics. A failed seed aborts the run instead of silently testing an unseeded
environment.
"""

from __future__ import annotations

from uuid import uuid4

import httpx
from locust.env import Environment
from locust.exception import StopTest
from locust.runners import WorkerRunner

from clients.http.client import HttpClient
from clients.http.example_api import ExampleApi
from config import get_settings


class ExampleSeeder:
    """Creates the entities a scenario expects to exist."""

    def __init__(self, api: ExampleApi) -> None:
        self._api = api

    def seed(self, item_name: str) -> None:
        """Create one item; raise ``httpx.HTTPStatusError`` when the API rejects it."""
        self._api.create_item(item_name).raise_for_status()


def seed_example_items(environment: Environment, **_: object) -> None:
    """``events.test_start`` listener: seed once per run, never on workers, abort on failure."""
    if isinstance(environment.runner, WorkerRunner):
        return
    if environment.host is None:
        raise StopTest("--host is required for seeding")
    settings = get_settings().http
    try:
        with httpx.Client(
            base_url=environment.host,
            timeout=httpx.Timeout(settings.timeout),
            verify=settings.verify_ssl,
        ) as raw:
            ExampleSeeder(ExampleApi(HttpClient(raw))).seed(f"seed-item-{uuid4()}")
    except Exception as exc:
        environment.process_exit_code = 1
        raise StopTest(f"Seeding failed: {exc}") from exc
