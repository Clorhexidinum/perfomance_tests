from collections.abc import Iterator

import grpc
import pytest

from clients.grpc import EchoClient, LocustGrpcInterceptor, create_channel
from config import GrpcSettings
from mock_service.grpc_server import create_server
from proto import echo_pb2, echo_pb2_grpc


@pytest.fixture(scope="module")
def server_port() -> Iterator[int]:
    server, port = create_server("localhost:0", max_workers=4)
    server.start()
    yield port
    server.stop(grace=None)


@pytest.fixture
def channel(server_port, locust_env) -> Iterator[grpc.Channel]:
    settings = GrpcSettings(target=f"localhost:{server_port}")
    channel = create_channel(settings, interceptors=[LocustGrpcInterceptor(locust_env.events)])
    yield channel
    channel.close()


def test_generated_stubs_are_importable():
    assert echo_pb2.PingRequest(message="x").message == "x"
    assert hasattr(echo_pb2_grpc, "EchoServiceStub")


def test_ping_is_echoed_and_measured(channel, recorded_requests):
    echo = EchoClient(channel, timeout=2.0)

    assert echo.ping("hello") == "hello"

    event = recorded_requests[0]
    assert event["request_type"] == "GRPC"
    assert event["name"] == "/example.v1.EchoService/Ping"
    assert event["response_length"] == echo_pb2.PingResponse(message="hello").ByteSize()
    assert event["exception"] is None


def test_failed_rpc_is_recorded_and_raised(locust_env, recorded_requests):
    interceptor = LocustGrpcInterceptor(locust_env.events)
    channel = create_channel(GrpcSettings(target="localhost:1"), interceptors=[interceptor])
    try:
        with pytest.raises(grpc.RpcError):
            EchoClient(channel, timeout=0.3).ping("x")
    finally:
        channel.close()

    error = recorded_requests[0]["exception"]
    assert isinstance(error, grpc.RpcError)
    assert error.code() in {grpc.StatusCode.UNAVAILABLE, grpc.StatusCode.DEADLINE_EXCEEDED}
