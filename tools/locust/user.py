"""Shared Locust base user."""

from locust import User, between


class LocustBaseUser(User):
    """Base virtual user shared across all protocol scenarios."""

    host: str = "localhost"
    abstract = True
    wait_time = between(1, 3)
