"""gRPC echo scenario: one unary ``Ping`` per task iteration.

Run against the mock service::

    uv run python -m mock_service.grpc_server
    GRPC__TARGET=localhost:50051 uv run locust -f scenarios/grpc/echo/scenario.py --config profiles/smoke.conf
"""

from uuid import uuid4

from locust import task

from clients.grpc.echo_client import EchoClient
from tools.locust.grpc_user import GrpcBaseUser


class GrpcEchoUser(GrpcBaseUser):
    """Calls ``EchoService.Ping`` and checks the echo."""

    def on_start(self) -> None:
        """Build the typed client on the shared measured channel."""
        self.echo = EchoClient(self.channel, timeout=self.grpc_settings.timeout)

    @task
    def ping(self) -> None:
        """Send a unique payload and verify the echo."""
        payload = f"ping-{uuid4()}"
        # The RPC itself is measured by the channel interceptor; this check lands in the Exceptions tab.
        if self.echo.ping(payload) != payload:
            raise ValueError("Echo payload mismatch")
