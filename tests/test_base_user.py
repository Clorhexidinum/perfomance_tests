from argparse import Namespace

import pytest
from locust.env import Environment

from tools.locust import LocustBaseUser


class DummyUser(LocustBaseUser):
    pass


def _env(**options) -> Environment:
    return Environment(user_classes=[DummyUser], parsed_options=Namespace(**options) if options else None)


def test_user_rps_enables_constant_throughput():
    user = DummyUser(_env(user_rps=10.0, wait_min=1.0, wait_max=3.0))

    wait = user.wait_time()

    assert 0 <= wait <= 0.1


def test_between_bounds_when_rps_disabled():
    user = DummyUser(_env(user_rps=0.0, wait_min=1.0, wait_max=1.0))

    assert user.wait_time() == pytest.approx(1.0)


def test_defaults_without_parsed_options():
    user = DummyUser(_env())

    assert 1.0 <= user.wait_time() <= 3.0


def test_measure_reports_on_the_environment(recorded_requests, locust_env):
    user = DummyUser(locust_env)

    with user.measure("CUSTOM", "warm-up", stage="pre") as meta:
        meta.response_length = 5

    assert recorded_requests[0]["request_type"] == "CUSTOM"
    assert recorded_requests[0]["name"] == "warm-up"
    assert recorded_requests[0]["context"]["stage"] == "pre"
