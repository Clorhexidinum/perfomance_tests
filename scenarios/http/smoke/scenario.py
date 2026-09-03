"""HTTP smoke scenario: health checks plus a sequential create-and-read flow.

Run against the mock service::

    uv run uvicorn mock_service.http_app:app --port 8000
    uv run locust -f scenarios/http/smoke/scenario.py --config profiles/smoke.conf
"""

from uuid import uuid4

from locust import events, task

from clients.http.example_api import ExampleApi
from tools.locust import TypedSequentialTaskSet, TypedTaskSet
from tools.locust.http_user import HttpBaseUser
from tools.seeders.example_seeder import seed_example_items

events.test_start.add_listener(seed_example_items)


class SmokeTasks(TypedTaskSet[HttpBaseUser]):
    """Independent read-only checks."""

    def on_start(self) -> None:
        """Bind the API facade to the user's measured client."""
        self.api = ExampleApi(self.user.http)

    @task
    def health(self) -> None:
        """GET / once."""
        # A 5xx is already recorded as a failure by LocustHttpClient; no raise_for_status() needed.
        self.api.health()


class CreateItemFlow(TypedSequentialTaskSet[HttpBaseUser]):
    """Create an item, read it back, then hand control back to the user."""

    def on_start(self) -> None:
        """Bind the API facade to the user's measured client."""
        self.api = ExampleApi(self.user.http)

    @task
    def create_item(self) -> None:
        """Step 1: create an item with a unique name."""
        self._item_id = f"locust-item-{uuid4()}"
        self.api.create_item(name=self._item_id)

    @task
    def read_item(self) -> None:
        """Step 2: read it back, then return to the parent user."""
        self.api.get_item(self._item_id)
        self.interrupt()


class HttpSmokeUser(HttpBaseUser):
    """Weights: three smoke checks per create-and-read flow."""

    tasks = {SmokeTasks: 3, CreateItemFlow: 1}
