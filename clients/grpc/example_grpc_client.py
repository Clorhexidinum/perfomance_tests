"""Высокоуровневая обертка gRPC API для echo-примера."""

from clients.grpc.base_client import GRPCClient


class ExampleGRPCClient:
    """Пример типизированного gRPC-клиента."""

    def __init__(self, client: GRPCClient) -> None:
        self._client = client

    def ping(self, message: str) -> str:
        """Отправить ping payload и декодировать UTF-8 ответ."""
        response = self._client.unary_unary(
            method="/example.v1.EchoService/Ping",
            payload=message.encode("utf-8"),
        )
        return response.decode("utf-8")
