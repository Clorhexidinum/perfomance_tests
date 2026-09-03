"""Default report location: ``reports/<protocol>-<scenario>.<profile>.html``.

Config files cannot interpolate variables, so report names are derived here from the
locustfile path and ``--profile`` unless ``--html`` was given explicitly. CSV output has to
be requested on the command line (``--csv reports/http-smoke.smoke``) because Locust creates
the CSV writer before the ``init`` event fires.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from locust import events
from locust.env import Environment
from locust.runners import WorkerRunner

REPORTS_DIR = Path("reports")


def scenario_slug(locustfiles: Sequence[str] | None) -> str:
    """Turn ``.../scenarios/kafka/example/scenario.py`` into ``kafka-example``."""
    if not locustfiles:
        return "locust"
    path = Path(locustfiles[0])
    parts = list(path.parts)
    if "scenarios" in parts:
        tail = parts[parts.index("scenarios") + 1 :]
        if tail and tail[-1].endswith(".py"):
            tail = tail[:-1]
        if tail:
            return "-".join(tail)
    return path.stem


@events.init.add_listener
def default_html_report(environment: Environment, **_: object) -> None:
    """Point ``--html`` at a scenario- and profile-specific file unless the user set it."""
    options = environment.parsed_options
    if options is None or getattr(options, "html_file", None) or isinstance(environment.runner, WorkerRunner):
        return
    profile = environment.profile or "default"
    REPORTS_DIR.mkdir(exist_ok=True)
    options.html_file = str(REPORTS_DIR / f"{scenario_slug(environment.parsed_locustfiles)}.{profile}.html")
