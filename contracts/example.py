"""Pydantic models for Kafka example payloads."""

from pydantic import BaseModel


class ExampleEvent(BaseModel):
    """One entity inside Kafka example payload."""

    event_id: str
    event_type: str
    source: str
    message: str


class ExampleMessage(BaseModel):
    """Top-level Kafka message envelope."""

    data: list[ExampleEvent]
    type: str = "JSON"
