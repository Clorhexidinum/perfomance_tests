"""Typed facade over the generated ``EchoService`` stub. Replace it with your service."""

from __future__ import annotations

import grpc

from proto import echo_pb2, echo_pb2_grpc


class EchoClient:
    """Business-level wrapper; measurement happens in the channel interceptor."""

    def __init__(self, channel: grpc.Channel, *, timeout: float) -> None:
        self._stub = echo_pb2_grpc.EchoServiceStub(channel)
        self._timeout = timeout

    def ping(self, message: str) -> str:
        """``EchoService.Ping``: returns the echoed message."""
        response: echo_pb2.PingResponse = self._stub.Ping(echo_pb2.PingRequest(message=message), timeout=self._timeout)
        return response.message
