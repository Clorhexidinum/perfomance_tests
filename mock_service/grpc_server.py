"""gRPC mock echo-сервер для шаблонных сценариев."""

from concurrent.futures import ThreadPoolExecutor

import grpc


def _ping(request: bytes, context: grpc.ServicerContext) -> bytes:
    del context
    return request


def serve() -> None:
    """Запустить gRPC echo-сервер."""
    server = grpc.server(ThreadPoolExecutor(max_workers=10))
    generic_handler = grpc.method_handlers_generic_handler(
        "example.v1.EchoService",
        {"Ping": grpc.unary_unary_rpc_method_handler(_ping)},
    )
    server.add_generic_rpc_handlers((generic_handler,))
    server.add_insecure_port("[::]:50051")
    server.start()
    server.wait_for_termination()


if __name__ == "__main__":
    serve()
