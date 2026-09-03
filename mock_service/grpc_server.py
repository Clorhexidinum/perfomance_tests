"""Mock gRPC service implementing ``example.v1.EchoService`` from ``proto/echo.proto``.

Start it with ``uv run python -m mock_service.grpc_server [--port 50051]``.
"""

from __future__ import annotations

import argparse
import logging
from concurrent.futures import ThreadPoolExecutor

import grpc

from proto import echo_pb2, echo_pb2_grpc

logger = logging.getLogger(__name__)


class EchoServicer(echo_pb2_grpc.EchoServiceServicer):
    """Echoes the request message back."""

    def Ping(self, request: echo_pb2.PingRequest, context: grpc.ServicerContext) -> echo_pb2.PingResponse:  # noqa: N802
        """Return the same message."""
        del context
        return echo_pb2.PingResponse(message=request.message)


def create_server(address: str = "[::]:50051", *, max_workers: int = 32) -> tuple[grpc.Server, int]:
    """Build a server bound to ``address``; returns it with the bound port (useful with port 0)."""
    server = grpc.server(ThreadPoolExecutor(max_workers=max_workers))
    echo_pb2_grpc.add_EchoServiceServicer_to_server(EchoServicer(), server)
    port = server.add_insecure_port(address)
    return server, port


def main(argv: list[str] | None = None) -> None:
    """Run the server until interrupted."""
    parser = argparse.ArgumentParser(description="Mock gRPC echo service")
    parser.add_argument("--host", default="[::]", help="bind address (default: all interfaces)")
    parser.add_argument("--port", type=int, default=50051)
    parser.add_argument("--workers", type=int, default=32, help="thread pool size")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    server, port = create_server(f"{args.host}:{args.port}", max_workers=args.workers)
    server.start()
    logger.info("gRPC echo server listening on %s:%d", args.host, port)
    server.wait_for_termination()


if __name__ == "__main__":
    main()
