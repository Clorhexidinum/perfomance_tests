"""Pydantic contracts for the example Kafka payload. Replace with your topic's schema."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

EventType = Literal["created", "updated", "deleted"]
EventSource = Literal["api", "worker", "scheduler"]


class ExampleEvent(BaseModel):
    """One business event carried inside :class:`ExampleMessage`."""

    event_id: UUID
    event_type: EventType
    source: EventSource
    message: str
    occurred_at: datetime


class ExampleMessage(BaseModel):
    """Envelope written to the topic as JSON (``model_dump_json()``)."""

    message_id: UUID
    data: list[ExampleEvent] = Field(min_length=1)
