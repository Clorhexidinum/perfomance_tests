"""Block until a service accepts connections. Used by compose healthchecks, CI and local runs.

Usage::

    uv run python scripts/wait_for.py http  http://localhost:8000/   [--timeout 30] [--interval 1]
    uv run python scripts/wait_for.py tcp   localhost:9092
    uv run python scripts/wait_for.py grpc  localhost:50051
    uv run python scripts/wait_for.py kafka localhost:9092

Exit code 0 when the target is ready, 1 when ``--timeout`` seconds pass. Only ``grpc`` and
``kafka`` import their client libraries, so the script also works in minimal images for
``http``/``tcp`` checks.
"""

from __future__ import annotations

import argparse
import socket
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable

Probe = Callable[[str, float], bool]


def _split_host_port(target: str) -> tuple[str, int]:
    host, _, port = target.rpartition(":")
    if not host or not port.isdigit():
        raise SystemExit(f"expected host:port, got {target!r}")
    return host, int(port)


def probe_http(target: str, timeout: float) -> bool:
    """Ready when the server answers with any status below 500."""
    try:
        with urllib.request.urlopen(target, timeout=timeout) as response:
            return response.status < 500
    except urllib.error.HTTPError as error:
        return error.code < 500
    except OSError:
        return False


def probe_tcp(target: str, timeout: float) -> bool:
    """Ready when a TCP connection can be opened."""
    host, port = _split_host_port(target)
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def probe_grpc(target: str, timeout: float) -> bool:
    """Ready when the gRPC channel reaches the READY state."""
    import grpc

    channel = grpc.insecure_channel(target)
    try:
        grpc.channel_ready_future(channel).result(timeout=timeout)
    except grpc.FutureTimeoutError:
        return False
    finally:
        channel.close()
    return True


def probe_kafka(target: str, timeout: float) -> bool:
    """Ready when the broker answers a metadata request."""
    from confluent_kafka import KafkaException
    from confluent_kafka.admin import AdminClient

    try:
        AdminClient({"bootstrap.servers": target}).list_topics(timeout=timeout)
    except KafkaException:
        return False
    return True


PROBES: dict[str, Probe] = {"http": probe_http, "tcp": probe_tcp, "grpc": probe_grpc, "kafka": probe_kafka}


def wait_for(kind: str, target: str, *, timeout: float, interval: float) -> bool:
    """Poll ``target`` with the ``kind`` probe until it is ready or ``timeout`` elapses."""
    probe = PROBES[kind]
    deadline = time.monotonic() + timeout
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        if probe(target, min(interval * 2, remaining)):
            return True
        time.sleep(min(interval, max(deadline - time.monotonic(), 0)))


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description="Wait until a service is reachable")
    parser.add_argument("kind", choices=sorted(PROBES))
    parser.add_argument("target", help="URL for http, host:port otherwise")
    parser.add_argument("--timeout", type=float, default=30.0, help="seconds to keep trying (default 30)")
    parser.add_argument("--interval", type=float, default=1.0, help="seconds between attempts (default 1)")
    args = parser.parse_args(argv)

    if wait_for(args.kind, args.target, timeout=args.timeout, interval=args.interval):
        print(f"{args.kind} {args.target} is ready")
        return 0
    print(f"{args.kind} {args.target} not ready after {args.timeout:g}s", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
