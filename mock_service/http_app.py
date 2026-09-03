"""Mock HTTP service the example scenarios run against.

Start it with ``uv run uvicorn mock_service.http_app:app --port 8000``.
"""

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Performance test mock service")


class ItemPayload(BaseModel):
    """Body of ``POST /api/v1/items``."""

    name: str


@app.get("/")
def health() -> dict[str, str]:
    """Liveness endpoint."""
    return {"status": "ok"}


@app.post("/api/v1/items", status_code=201)
def create_item(payload: ItemPayload) -> dict[str, str]:
    """Pretend to create an item; the id is the name."""
    return {"id": payload.name, "status": "created"}


@app.get("/api/v1/items/{item_id}")
def get_item(item_id: str) -> dict[str, str]:
    """Pretend to read an item."""
    return {"id": item_id, "status": "ok"}
