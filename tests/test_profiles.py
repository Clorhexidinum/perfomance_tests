from pathlib import Path

import pytest
from locust.argument_parser import get_parser

import tools.locust  # noqa: F401  (registers the profile options)

ROOT = Path(__file__).resolve().parents[1]

PROFILES = sorted((ROOT / "profiles").glob("*.conf"))
SCENARIO = ROOT / "scenarios" / "http" / "smoke" / "scenario.py"


def _parse(profile: Path):
    parser = get_parser(default_config_files=[str(ROOT / "locust.conf")])
    return parser.parse_args(["-f", str(SCENARIO), "--config", str(profile)])


@pytest.mark.parametrize("profile", PROFILES, ids=lambda p: p.stem)
def test_profile_parses_and_is_named(profile: Path):
    options = _parse(profile)

    assert options.profile == profile.stem
    assert options.num_users > 0
    assert options.spawn_rate > 0
    assert options.run_time > 0
    assert options.headless is True  # from the root locust.conf


def test_constant_rps_profile_targets_100_rps():
    options = _parse(ROOT / "profiles" / "constant_100rps_5m.conf")

    assert options.num_users * options.user_rps == 100
    assert options.run_time == 300


@pytest.mark.parametrize(
    ("profile", "shape"), [("step", "step"), ("spike", "spike"), ("ramp", "none"), ("smoke", "none")]
)
def test_profiles_select_expected_shape(profile: str, shape: str):
    assert _parse(ROOT / "profiles" / f"{profile}.conf").load_shape == shape


def test_unknown_profile_key_is_rejected(tmp_path: Path):
    bad = tmp_path / "bad.conf"
    bad.write_text("users = 1\nspaw-rate = 1\n", encoding="utf-8")

    with pytest.raises(SystemExit):
        _parse(bad)
