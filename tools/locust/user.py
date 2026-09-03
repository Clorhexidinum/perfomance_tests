"""Shared base user: pacing driven by CLI/profile options plus an ad-hoc measurement helper."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Any

from locust import User, between, constant_throughput
from locust.env import Environment

from tools.locust.measure import RequestMeta, measured_request


class LocustBaseUser(User):
    """Base class for every virtual user in this template.

    Pacing is not hard-coded in scenarios: ``--user-rps`` (from a profile) turns on
    ``constant_throughput``, otherwise ``between(--wait-min, --wait-max)`` is used.
    """

    abstract = True

    def __init__(self, environment: Environment) -> None:
        super().__init__(environment)
        options = environment.parsed_options  # None when the Environment is built programmatically
        user_rps = float(getattr(options, "user_rps", 0.0) or 0.0)
        self._wait_fn: Callable[[User], float]
        if user_rps > 0:
            self._wait_fn = constant_throughput(user_rps)
        else:
            wait_min = float(getattr(options, "wait_min", 1.0))
            wait_max = float(getattr(options, "wait_max", 3.0))
            self._wait_fn = between(wait_min, max(wait_min, wait_max))

    def wait_time(self) -> float:
        """Seconds to wait before the next task, as configured by the active profile."""
        return self._wait_fn(self)

    def measure(self, request_type: str, name: str, **context: Any) -> AbstractContextManager[RequestMeta]:
        """Measure an arbitrary block as one request (for code without a Locust-aware client).

        Example::

            with self.measure("CUSTOM", "warm-cache") as meta:
                meta.response_length = do_work()
        """
        return measured_request(
            self.environment.events,
            request_type,
            name,
            context={**self.context(), **context},
        )
