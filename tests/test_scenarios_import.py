from pathlib import Path

import pytest
from locust.util.load_locustfile import load_locustfile

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = sorted((ROOT / "scenarios").glob("*/*/scenario.py"))


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda p: f"{p.parents[1].name}/{p.parent.name}")
def test_scenario_loads_without_protocol_settings(scenario: Path):
    """Importing a locustfile must not need KAFKA__*/GRPC__* variables; settings are read lazily."""
    user_classes, shape_classes = load_locustfile(str(scenario))

    assert len(user_classes) == 1, f"expected exactly one runnable User class, got {sorted(user_classes)}"
    assert shape_classes == [], "the profile shape must stay hidden from locustfile discovery"
