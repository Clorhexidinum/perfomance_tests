"""Seeder for sample entities."""

from httpx import Client

from clients.http.base_client import HTTPClient
from clients.http.example_api_client import ExampleApiClient
from config import settings


class ExampleSeeder:
    """Prepare base entities before load test."""

    def seed(self, item_name: str) -> None:
        """Create one entity via API."""
        if settings.http_target is None:
            raise ValueError("HTTP target config is not set")

        base_url = settings.http_target.host.unicode_string()
        with Client(base_url=base_url, timeout=settings.http_target.timeout) as raw_client:
            http_client = HTTPClient(client=raw_client)
            api = ExampleApiClient(client=http_client)
            response = api.create_item(name=item_name)
            response.raise_for_status()
