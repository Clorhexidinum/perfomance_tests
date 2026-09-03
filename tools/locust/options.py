"""Extra command-line options that make load profiles configurable from ``profiles/*.conf``.

Locust turns every ``key = value`` line of a config file into the matching ``--key`` argument,
so the options registered here can be set in a profile, in the environment (``LOCUST_USER_RPS``)
or on the command line with the usual precedence: CLI > environment > ``--config`` > ``locust.conf``.
A key that has no registered option fails fast with "unrecognized arguments".
"""

from locust import events
from locust.argument_parser import LocustArgumentParser

LOAD_SHAPES = ("none", "step", "spike")


@events.init_command_line_parser.add_listener
def register_options(parser: LocustArgumentParser, **_: object) -> None:
    """Register pacing and load-shape options (also shown in the web UI form)."""
    parser.add_argument(
        "--user-rps",
        type=float,
        default=0.0,
        env_var="LOCUST_USER_RPS",
        help="Target task iterations per second PER USER (constant_throughput). "
        "0 disables it and --wait-min/--wait-max apply instead. Total RPS = users x user-rps.",
    )
    parser.add_argument(
        "--wait-min",
        type=float,
        default=1.0,
        env_var="LOCUST_WAIT_MIN",
        help="Lower bound of the random think time between tasks, seconds (ignored when --user-rps > 0).",
    )
    parser.add_argument(
        "--wait-max",
        type=float,
        default=3.0,
        env_var="LOCUST_WAIT_MAX",
        help="Upper bound of the random think time between tasks, seconds (ignored when --user-rps > 0).",
    )
    parser.add_argument(
        "--load-shape",
        choices=LOAD_SHAPES,
        default="none",
        env_var="LOCUST_LOAD_SHAPE",
        help="Custom load shape. 'none' keeps the native --users/--spawn-rate/--run-time behaviour "
        "(a linear ramp is just a low --spawn-rate).",
    )
    parser.add_argument(
        "--step-users",
        type=int,
        default=10,
        env_var="LOCUST_STEP_USERS",
        help="[--load-shape step] Users added per step; --users is the cap.",
    )
    parser.add_argument(
        "--step-duration",
        type=int,
        default=60,
        env_var="LOCUST_STEP_DURATION",
        help="[--load-shape step] Seconds per step.",
    )
    parser.add_argument(
        "--spike-users",
        type=int,
        default=100,
        env_var="LOCUST_SPIKE_USERS",
        help="[--load-shape spike] Users during the spike; --users is the baseline.",
    )
    parser.add_argument(
        "--spike-start",
        type=int,
        default=60,
        env_var="LOCUST_SPIKE_START",
        help="[--load-shape spike] Seconds from start until the spike begins.",
    )
    parser.add_argument(
        "--spike-duration",
        type=int,
        default=30,
        env_var="LOCUST_SPIKE_DURATION",
        help="[--load-shape spike] Spike length in seconds.",
    )
