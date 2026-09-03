"""Client interceptor that reports every unary RPC to Locust.

Attach it once to the channel (see :func:`clients.grpc.channel.create_channel`) and every
generated stub method is measured automatically: ``request_type`` is ``GRPC``, ``name`` is the
full method path (``/example.v1.EchoService/Ping``), ``response_length`` is the serialized
response size, and a failed RPC is recorded with its ``grpc.RpcError`` before it propagates.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

import grpc

from tools.locust.measure import measured_request

if TYPE_CHECKING:
    from locust.event import Events


class LocustGrpcInterceptor(grpc.UnaryUnaryClientInterceptor):
    """Measure unary-unary calls made through an intercepted channel."""

    request_type = "GRPC"

    def __init__(self, events: Events, *, context: Callable[[], dict[str, Any]] | None = None) -> None:
        self._events = events
        self._context = context or dict

    def intercept_unary_unary(
        self,
        continuation: Callable[[grpc.ClientCallDetails, Any], Any],
        client_call_details: grpc.ClientCallDetails,
        request: Any,
    ) -> Any:
        """Invoke the RPC, record its outcome and hand the call back to the stub."""
        method = str(getattr(client_call_details, "method", "<unknown>"))  # attribute of the concrete details
        with measured_request(self._events, self.request_type, method, context=self._context()) as meta:
            call = continuation(client_call_details, request)  # a completed Call; does not raise
            error = call.exception()
            if error is not None:
                meta.exception = error
            else:
                response = call.result()
                meta.response = response
                meta.response_length = response.ByteSize() if hasattr(response, "ByteSize") else 0
        return call  # the stub calls .result() and raises the RpcError, if any, in the task
