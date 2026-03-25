"""Фабрики для генерации примерных payload."""

from faker import Faker

from contracts.example import ExampleEvent

_faker = Faker()


def generate_example_event() -> ExampleEvent:
    """Сгенерировать одно примерное событие."""
    return ExampleEvent(
        event_id=_faker.uuid4(),
        event_type=_faker.random_element(("created", "updated", "deleted")),
        source=_faker.random_element(("api", "worker", "scheduler")),
        message=_faker.sentence(nb_words=6),
    )


def generate_example_events(count: int = 1) -> list[ExampleEvent]:
    """Сгенерировать несколько примерных событий."""
    return [generate_example_event() for _ in range(count)]
