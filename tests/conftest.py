"""Shared fixtures.

``LOCUST_SKIP_MONKEY_PATCH`` must be set before anything imports ``locust``; otherwise gevent
monkey-patches the interpreter and the in-process gRPC server and ``TestClient`` misbehave.
"""

import os

os.environ.setdefault("LOCUST_SKIP_MONKEY_PATCH", "1")

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from locust.env import Environment  # noqa: E402

from config import get_settings  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SETTINGS_PREFIXES = ("HTTP__", "KAFKA__", "GRPC__", "LOCUST_")


@pytest.fixture(autouse=True)
def _isolated_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """Run each test in an empty directory without the developer's .env or exported settings."""
    for name in list(os.environ):
        if name.startswith(SETTINGS_PREFIXES) and name != "LOCUST_SKIP_MONKEY_PATCH":
            monkeypatch.delenv(name)
    monkeypatch.chdir(tmp_path)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def locust_env() -> Environment:
    """A bare Locust environment (no runner, no parsed options)."""
    return Environment(user_classes=[], parsed_options=None)


@pytest.fixture
def recorded_requests(locust_env: Environment) -> list[dict]:
    """Every ``request`` event fired on ``locust_env`` as a list of keyword dicts."""
    seen: list[dict] = []
    locust_env.events.request.add_listener(lambda **kwargs: seen.append(kwargs))
    return seen
