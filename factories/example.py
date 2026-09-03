"""Test-data factories for the example contracts.

Convention: factories return complete, valid contract objects (envelope included); scenarios
only serialize them. Keep randomness here so scenarios stay declarative.
"""

from datetime import UTC, datetime
from typing import get_args
from uuid import uuid4

from faker import Faker

from contracts.example import EventSource, EventType, ExampleEvent, ExampleMessage

_faker = Faker(locale="en_US")
_EVENT_TYPES: tuple[EventType, ...] = get_args(EventType)
_EVENT_SOURCES: tuple[EventSource, ...] = get_args(EventSource)


def generate_example_event() -> ExampleEvent:
    """One random event."""
    return ExampleEvent(
        event_id=uuid4(),
        event_type=_faker.random_element(_EVENT_TYPES),
        source=_faker.random_element(_EVENT_SOURCES),
        message=_faker.sentence(nb_words=6),
        occurred_at=datetime.now(tz=UTC),
    )


def generate_example_events(count: int = 1) -> list[ExampleEvent]:
    """``count`` random events."""
    return [generate_example_event() for _ in range(count)]


def generate_example_message(count: int = 1) -> ExampleMessage:
    """A ready-to-send envelope with ``count`` events."""
    return ExampleMessage(message_id=uuid4(), data=generate_example_events(count))
