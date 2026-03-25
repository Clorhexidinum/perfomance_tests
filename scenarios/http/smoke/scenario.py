"""Locust HTTP scenario with smoke and sequence task sets."""

from uuid import uuid4

from httpx import Client
from httpx import Timeout as HTTPXTimeout
from locust import SequentialTaskSet, TaskSet, between, events, task

from clients.http import ExampleApiClient, HTTPClient, LocustHTTPClient
from config import settings
from tools.locust.user import LocustBaseUser
from tools.logging import configure_logging
from tools.seeders.example_seeder import ExampleSeeder

configure_logging()


@events.test_start.add_listener
def seed_on_test_start(environment: object, **kwargs: object) -> None:
    del environment, kwargs
    ExampleSeeder().seed(item_name=f"seed-item-{uuid4()}")


class SmokeTaskSet(TaskSet):
    """Smoke checks for HTTP API."""

    @task
    def health(self) -> None:
        """Call health endpoint."""
        user = self.user
        assert isinstance(user, HttpTargetUser)
        user.api.health().raise_for_status()


class CreateItemSequence(SequentialTaskSet):
    """Sequential creation flow."""

    def on_start(self) -> None:
        self._item_name = f"locust-item-{uuid4()}"

    @task
    def create_item(self) -> None:
        """Create item endpoint call."""
        user = self.user
        assert isinstance(user, HttpTargetUser)
        response = user.api.create_item(name=self._item_name)
        response.raise_for_status()

    @task
    def health(self) -> None:
        """Validate health after create."""
        user = self.user
        assert isinstance(user, HttpTargetUser)
        user.api.health().raise_for_status()
        self.interrupt()


class HttpTargetUser(LocustBaseUser):
    """HTTP user backed by Locust-aware HTTP client."""

    wait_time = between(0.1, 1.0)
    tasks = [SmokeTaskSet, CreateItemSequence]

    def on_start(self) -> None:
        """Initialize HTTP API client."""
        if settings.http_target is None:
            raise ValueError("HTTP target config is not set")
        self._raw_client = Client(
            base_url=settings.http_target.host.unicode_string(),
            timeout=HTTPXTimeout(settings.http_target.timeout),
        )
        base_client = HTTPClient(client=self._raw_client)
        self.api = ExampleApiClient(client=LocustHTTPClient(client=base_client))

    def on_stop(self) -> None:
        """Close HTTP client."""
        self._raw_client.close()
