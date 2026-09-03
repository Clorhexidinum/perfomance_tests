"""Locust glue shared by all scenarios.

Importing this package registers the extra command-line options, the optional profile shape
and the default HTML report path (they are Locust event listeners), and exposes the base user
and measurement helpers.
"""

from tools.locust import options as _options  # noqa: F401  (registers listeners)
from tools.locust import reports as _reports  # noqa: F401
from tools.locust import shape as _shape  # noqa: F401
from tools.locust.measure import RequestMeta, fire_request, measured_request
from tools.locust.taskset import TypedSequentialTaskSet, TypedTaskSet
from tools.locust.user import LocustBaseUser

__all__ = [
    "LocustBaseUser",
    "RequestMeta",
    "TypedSequentialTaskSet",
    "TypedTaskSet",
    "fire_request",
    "measured_request",
]
