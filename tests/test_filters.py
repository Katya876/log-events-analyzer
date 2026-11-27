from datetime import datetime, timezone

from log_analyzer.filters import EventFilter
from log_analyzer.models import Event


def event(hour: int, minute: int, level: str = "INFO", source: str = "auth-api") -> Event:
    return Event(
        datetime(2026, 9, 1, hour, minute, tzinfo=timezone.utc),
        level,
        source,
        "CODE",
        "message",
        1,
    )


def test_no_filters_accepts_everything():
    assert EventFilter().matches(event(1, 0)) is True


def test_start_is_inclusive_end_is_exclusive():
    filt = EventFilter(
        start=datetime(2026, 9, 1, 10, 0, tzinfo=timezone.utc),
        end=datetime(2026, 9, 1, 10, 0, 1, tzinfo=timezone.utc),
    )
    assert filt.matches(event(10, 0)) is True
    assert filt.matches(event(10, 0) ) is True
    later = Event(
        datetime(2026, 9, 1, 10, 0, 1, tzinfo=timezone.utc), "INFO", "src", "CODE", "m", 2
    )
    assert filt.matches(later) is False
    earlier = Event(
        datetime(2026, 9, 1, 9, 59, 59, tzinfo=timezone.utc), "INFO", "src", "CODE", "m", 3
    )
    assert filt.matches(earlier) is False


def test_level_and_source_filters_combine():
    filt = EventFilter(level="ERROR", source="payment-worker")
    assert filt.matches(event(1, 0, "ERROR", "payment-worker")) is True
    assert filt.matches(event(1, 0, "INFO", "payment-worker")) is False
    assert filt.matches(event(1, 0, "ERROR", "auth-api")) is False
