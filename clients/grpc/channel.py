"""Channel factory for gRPC clients."""

from __future__ import annotations

from collections.abc import Sequence

import grpc

from config import GrpcSettings


def create_channel(
    settings: GrpcSettings,
    *,
    interceptors: Sequence[grpc.UnaryUnaryClientInterceptor] = (),
) -> grpc.Channel:
    """Open a channel to ``settings.target`` (TLS when ``use_tls``), wrapped in ``interceptors``."""
    if settings.use_tls:
        channel = grpc.secure_channel(settings.target, grpc.ssl_channel_credentials())
    else:
        channel = grpc.insecure_channel(settings.target)
    return grpc.intercept_channel(channel, *interceptors) if interceptors else channel
