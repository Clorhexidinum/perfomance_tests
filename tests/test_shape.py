from argparse import Namespace

import pytest
from locust.env import Environment
from locust.util.load_locustfile import is_shape_class

from tools.locust.shape import ProfileShape, install_profile_shape


def _options(**overrides) -> Namespace:
    base = {
        "run_time": 300,
        "num_users": 50,
        "spawn_rate": 10.0,
        "load_shape": "step",
        "step_users": 10,
        "step_duration": 60,
        "spike_users": 100,
        "spike_start": 60,
        "spike_duration": 30,
    }
    return Namespace(**{**base, **overrides})


def _shape_at(shape: ProfileShape, seconds: float, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(shape, "get_run_time", lambda: seconds)
    return shape.tick()


def test_shape_is_hidden_from_locustfile_discovery():
    assert ProfileShape.abstract is True
    assert is_shape_class(ProfileShape) is False


def test_step_profile_grows_until_the_cap_and_stops_at_run_time(monkeypatch):
    shape = ProfileShape(_options(load_shape="step", num_users=25))

    assert _shape_at(shape, 0, monkeypatch) == (10, 10.0)
    assert _shape_at(shape, 61, monkeypatch) == (20, 10.0)
    assert _shape_at(shape, 130, monkeypatch) == (25, 10.0)
    assert _shape_at(shape, 300, monkeypatch) is None


def test_spike_profile(monkeypatch):
    shape = ProfileShape(_options(load_shape="spike", num_users=10))

    assert _shape_at(shape, 10, monkeypatch) == (10, 10.0)
    assert _shape_at(shape, 75, monkeypatch) == (100, 10.0)
    assert _shape_at(shape, 95, monkeypatch) == (10, 10.0)


def test_run_time_given_as_string_is_parsed(monkeypatch):
    shape = ProfileShape(_options(run_time="2m"))

    assert _shape_at(shape, 119, monkeypatch) is not None
    assert _shape_at(shape, 120, monkeypatch) is None


def test_install_skips_when_no_shape_requested():
    env = Environment(user_classes=[], parsed_options=_options(load_shape="none"))

    install_profile_shape(env)

    assert env.shape_class is None


def test_install_attaches_profile_shape():
    env = Environment(user_classes=[], parsed_options=_options(load_shape="spike"))

    install_profile_shape(env)

    assert isinstance(env.shape_class, ProfileShape)
