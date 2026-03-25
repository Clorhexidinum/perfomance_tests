"""Базовый gRPC-клиент для unary-unary запросов."""

from typing import cast

import grpc


class GRPCClient:
    """Низкоуровневая обертка над gRPC-клиентом."""

    def __init__(self, target: str) -> None:
        self._channel = grpc.insecure_channel(target)

    def unary_unary(self, method: str, payload: bytes, timeout: float = 5.0) -> bytes:
        """Выполнить unary-unary запрос и вернуть ответ в байтах."""
        rpc = self._channel.unary_unary(method=method)
        response = rpc(payload, timeout=timeout)
        return cast(bytes, response)

    def close(self) -> None:
        """Закрыть внутренний gRPC-канал."""
        self._channel.close()
