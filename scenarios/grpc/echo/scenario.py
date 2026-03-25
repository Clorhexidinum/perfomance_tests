"""gRPC echo-сценарий для Locust."""

import time
from typing import Any
from uuid import uuid4

from locust import events, task

from clients.grpc import ExampleGRPCClient, GRPCClient
from config import settings
from tools.locust.user import LocustBaseUser
from tools.logging import configure_logging

configure_logging()


class GRPCEchoUser(LocustBaseUser):
    """Простой gRPC echo-пользователь."""

    def on_start(self) -> None:
        self._grpc_client = GRPCClient(target=settings.grpc.target)
        self._echo = ExampleGRPCClient(client=self._grpc_client)

    def on_stop(self) -> None:
        self._grpc_client.close()

    @task
    def ping(self) -> None:
        """Отправить ping-сообщение и записать метрики Locust."""
        payload = f"ping-{uuid4()}"
        start_time = time.time()
        exception: Exception | None = None
        try:
            response = self._echo.ping(payload)
            if response != payload:
                raise ValueError("Unexpected gRPC response payload")
        except Exception as error:  # noqa: BLE001
            exception = error
        finally:
            total_time = (time.time() - start_time) * 1000.0
            fire: Any = events.request.fire
            fire(
                request_type="grpc",
                name="/example.v1.EchoService/Ping",
                response_time=total_time,
                response_length=len(payload),
                exception=exception,
            )
