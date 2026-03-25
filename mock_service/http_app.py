"""HTTP mock-сервис для шаблонных сценариев."""

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Performance Test Mock Service")


class ItemPayload(BaseModel):
    """Payload для эндпоинта создания сущности."""

    name: str


@app.get("/")
def health() -> dict[str, str]:
    """Эндпоинт проверки доступности."""
    return {"status": "ok"}


@app.post("/api/v1/items")
def create_item(payload: ItemPayload) -> dict[str, str]:
    """Эндпоинт создания сущности для шаблонных тестов."""
    return {"id": payload.name, "status": "created"}
