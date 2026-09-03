from contracts.example import ExampleMessage
from factories.example import generate_example_event, generate_example_events, generate_example_message


def test_message_contains_requested_events():
    message = generate_example_message(count=3)

    assert len(message.data) == 3
    assert len({event.event_id for event in message.data}) == 3


def test_message_round_trips_through_json():
    message = generate_example_message()

    assert ExampleMessage.model_validate_json(message.model_dump_json()) == message


def test_events_respect_literal_fields():
    for event in generate_example_events(20):
        assert event.event_type in {"created", "updated", "deleted"}
        assert event.source in {"api", "worker", "scheduler"}
        assert event.occurred_at.tzinfo is not None


def test_message_ids_are_unique():
    assert generate_example_message().message_id != generate_example_message().message_id
    assert generate_example_event().event_id != generate_example_event().event_id
