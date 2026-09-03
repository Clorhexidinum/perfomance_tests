"""Single place where requests are reported to Locust.

Every protocol client in this template funnels its measurements through
:func:`measured_request` (synchronous calls) or :func:`fire_request` (asynchronous
completions such as Kafka delivery reports), so all protocols behave the same way:

* duration is measured with ``time.perf_counter`` (monotonic); ``start_time`` is wall-clock;
* the event is fired on ``environment.events``, never on the process-global hooks;
* an exception raised inside the block is recorded as a failure **and re-raised**;
* a failure that must not interrupt the caller (an HTTP 5xx, a Kafka delivery error) is
  recorded by assigning ``meta.exception`` explicitly.

``response_length`` convention: HTTP - bytes of the response body; gRPC - serialized size of
the response message; Kafka - bytes of the produced payload (there is no response body).
"""

from __future__ import annotations

import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from locust.event import Events


@dataclass(slots=True)
class RequestMeta:
    """Payload of one Locust ``request`` event. Mutate it inside :func:`measured_request`."""

    request_type: str
    name: str
    response_length: int = 0
    exception: BaseException | None = None
    context: dict[str, Any] = field(default_factory=dict)
    response: Any = None
    start_time: float = field(default_factory=time.time)
    response_time: float = 0.0

    def fire(self, events: Events) -> None:
        """Publish this measurement on the given event hooks."""
        events.request.fire(
            request_type=self.request_type,
            name=self.name,
            response_time=self.response_time,
            response_length=self.response_length,
            response=self.response,
            context=self.context,
            exception=self.exception,
            start_time=self.start_time,
        )


@contextmanager
def measured_request(
    events: Events,
    request_type: str,
    name: str,
    *,
    context: Mapping[str, Any] | None = None,
) -> Iterator[RequestMeta]:
    """Time the enclosed block and report it as one request.

    Args:
        events: ``environment.events`` of the running test.
        request_type: Stats column, e.g. ``GET``, ``GRPC``, ``KAFKA``.
        name: Stats row; keep it low-cardinality (a path template, a topic, an RPC method).
        context: Extra data forwarded to ``request`` listeners.

    Yields:
        The :class:`RequestMeta` that will be fired; set ``response_length``, ``response`` or
        ``exception`` on it as needed.
    """
    meta = RequestMeta(request_type=request_type, name=name, context=dict(context or {}))
    started = time.perf_counter()
    try:
        yield meta
    except Exception as exc:
        meta.exception = exc
        raise
    finally:
        meta.response_time = (time.perf_counter() - started) * 1000.0
        meta.fire(events)


def fire_request(events: Events, meta: RequestMeta) -> None:
    """Report a measurement that completed asynchronously (``response_time`` already set)."""
    meta.fire(events)
