"""One parameter-driven load shape, enabled with ``--load-shape step|spike``.

A ``LoadTestShape`` subclass defined in a locustfile is picked up automatically and then
controls *every* run, so this shape is marked ``abstract`` and is only attached to the
environment (in an ``init`` listener) when a profile asks for it. Everything else - plain
runs and linear ramps - uses Locust's native ``--users/--spawn-rate/--run-time``.
"""

from __future__ import annotations

from argparse import Namespace

from locust import LoadTestShape, events
from locust.env import Environment
from locust.runners import WorkerRunner
from locust.util.timespan import parse_timespan


class ProfileShape(LoadTestShape):
    """Step or spike profile driven by parsed command-line options."""

    abstract = True  # hidden from Locust's locustfile scan; installed explicitly below
    use_common_options = True  # we honour --users, --spawn-rate and --run-time ourselves

    def __init__(self, options: Namespace) -> None:
        super().__init__()
        self._options = options

    def _run_time_seconds(self) -> float | None:
        run_time = self._options.run_time
        if run_time is None:
            return None
        return float(parse_timespan(run_time)) if isinstance(run_time, str) else float(run_time)

    def tick(self) -> tuple[int, float] | None:
        """Return ``(user_count, spawn_rate)`` for the current second, or ``None`` to stop.

        With a shape installed Locust arms its own ``--run-time`` timer only after the shape
        finishes, so the shape has to end the run itself.
        """
        elapsed = self.get_run_time()
        run_time = self._run_time_seconds()
        if run_time is not None and elapsed >= run_time:
            return None

        users = int(self._options.num_users or 1)
        spawn_rate = float(self._options.spawn_rate or 1.0)
        shape = self._options.load_shape

        if shape == "step":
            step = int(elapsed // self._options.step_duration) + 1
            return (min(step * self._options.step_users, users), spawn_rate)
        if shape == "spike":
            start = self._options.spike_start
            in_spike = start <= elapsed < start + self._options.spike_duration
            return (self._options.spike_users if in_spike else users, spawn_rate)
        return (users, spawn_rate)


@events.init.add_listener
def install_profile_shape(environment: Environment, **_: object) -> None:
    """Attach :class:`ProfileShape` when ``--load-shape`` is not ``none``."""
    options = environment.parsed_options
    if options is None or getattr(options, "load_shape", "none") == "none":
        return
    if isinstance(environment.runner, WorkerRunner):
        return  # workers are driven by the master
    if environment.shape_class is not None:
        raise RuntimeError("--load-shape cannot be combined with a LoadTestShape defined in the locustfile")
    shape = ProfileShape(options)
    shape.runner = environment.runner
    environment.shape_class = shape
