"""Locust HTTP scenario with smoke and sequence task sets."""

from uuid import uuid4

from httpx import Client
from httpx import Timeout as HTTPXTimeout
from locust import SequentialTaskSet, TaskSet, between, events, task
from locust.env import Environment

from clients.http import ExampleApiClient, HTTPClient, LocustHTTPClient
from config import get_settings
from tools.locust.user import LocustBaseUser
from tools.seeders.example_seeder import ExampleSeeder


@events.test_start.add_listener
def seed_on_test_start(environment: Environment, **kwargs: object) -> None:
    del kwargs
    if environment.host is None:
        raise ValueError("--host is required for seeding")
    ExampleSeeder().seed(item_name=f"seed-item-{uuid4()}", base_url=environment.host)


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
        if self.host is None:
            raise ValueError("--host is required (host= in locust.conf or LOCUST_HOST)")
        http = get_settings().http
        self._raw_client = Client(
            base_url=self.host,
            timeout=HTTPXTimeout(http.timeout),
            verify=http.verify_ssl,
        )
        base_client = HTTPClient(client=self._raw_client)
        self.api = ExampleApiClient(client=LocustHTTPClient(client=base_client))

    def on_stop(self) -> None:
        """Close HTTP client."""
        self._raw_client.close()
