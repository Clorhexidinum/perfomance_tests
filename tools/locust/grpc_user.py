"""Base user and lifecycle hooks for gRPC scenarios.

All virtual users of a process share one intercepted channel (HTTP/2 multiplexes their RPCs).
gRPC's threads are made gevent-friendly with ``grpc.experimental.gevent.init_gevent()``, which
must run after Locust's monkey patching and before the first channel is created; importing this
module from a locustfile satisfies both.
"""

from __future__ import annotations

import gevent.monkey
import grpc
from locust import events
from locust.env import Environment

from clients.grpc.channel import create_channel
from clients.grpc.locust_interceptor import LocustGrpcInterceptor
from config import GrpcSettings, get_settings
from tools.locust.user import LocustBaseUser

if gevent.monkey.is_module_patched("socket"):
    from grpc.experimental import gevent as grpc_gevent

    grpc_gevent.init_gevent()

_shared_channel: grpc.Channel | None = None


def get_shared_channel(environment: Environment) -> grpc.Channel:
    """Return the process-wide measured channel, creating it on first use."""
    global _shared_channel
    if _shared_channel is None:
        settings = get_settings().require_grpc()
        interceptor = LocustGrpcInterceptor(environment.events)
        _shared_channel = create_channel(settings, interceptors=[interceptor])
    return _shared_channel


def reset_shared_channel() -> None:
    """Close and forget the shared channel (used at shutdown and in tests)."""
    global _shared_channel
    if _shared_channel is not None:
        _shared_channel.close()
        _shared_channel = None


@events.init.add_listener
def _check_grpc_settings(environment: Environment, **_: object) -> None:
    """Fail at startup, with the variable name, instead of at the first RPC."""
    get_settings().require_grpc()


@events.quitting.add_listener
def _on_quitting(**_: object) -> None:
    reset_shared_channel()


class GrpcBaseUser(LocustBaseUser):
    """Virtual user with access to the shared measured channel and the gRPC settings."""

    abstract = True

    channel: grpc.Channel
    """Intercepted channel; build generated stubs (or facades like ``EchoClient``) on it."""

    grpc_settings: GrpcSettings
    """Resolved ``GRPC__*`` settings (target, timeout, TLS)."""

    def __init__(self, environment: Environment) -> None:
        super().__init__(environment)
        self.grpc_settings = get_settings().require_grpc()
        self.channel = get_shared_channel(environment)
