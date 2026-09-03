"""Seeder for sample entities."""

from httpx import Client

from clients.http.base_client import HTTPClient
from clients.http.example_api_client import ExampleApiClient
from config import get_settings


class ExampleSeeder:
    """Prepare base entities before load test."""

    def seed(self, item_name: str, base_url: str) -> None:
        """Create one entity via API."""
        http = get_settings().http
        with Client(base_url=base_url, timeout=http.timeout, verify=http.verify_ssl) as raw_client:
            http_client = HTTPClient(client=raw_client)
            api = ExampleApiClient(client=http_client)
            response = api.create_item(name=item_name)
            response.raise_for_status()
