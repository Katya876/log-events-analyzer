from datetime import datetime, timezone

from log_analyzer.models import Event, LineIssue
from log_analyzer.parser import iter_records, parse_line, parse_timestamp

VALID = "2026-09-01T00:20:18Z | ERROR | payment-worker | PAYMENT_TIMEOUT | Payment provider timed out"


def test_parse_valid_line():
    record = parse_line(VALID, 7)
    assert isinstance(record, Event)
    assert record.line_number == 7
    assert record.level == "ERROR"
    assert record.source == "payment-worker"
    assert record.code == "PAYMENT_TIMEOUT"
    assert record.message == "Payment provider timed out"
    assert record.timestamp == datetime(2026, 9, 1, 0, 20, 18, tzinfo=timezone.utc)


def test_parse_line_with_explicit_offset():
    record = parse_line("2026-09-01T03:20:18+03:00 | INFO | gateway | OK | done", 1)
    assert isinstance(record, Event)
    assert record.timestamp == datetime(2026, 9, 1, 0, 20, 18, tzinfo=timezone.utc)


def test_parse_line_wrong_field_count():
    record = parse_line("2026-09-01T00:00:00Z | INFO | src | CODE", 3)
    assert isinstance(record, LineIssue)
    assert record.line_number == 3
    assert "5 полей" in record.reason


def test_parse_line_too_many_fields():
    record = parse_line("2026-09-01T00:00:00Z | INFO | src | CODE | msg | extra", 4)
    assert isinstance(record, LineIssue)
    assert "5 полей" in record.reason


def test_parse_line_empty_event_code():
    record = parse_line("2026-09-01T00:00:00Z | INFO | src |  | msg", 5)
    assert isinstance(record, LineIssue)
    assert record.reason == "пустое поле"


def test_parse_line_empty_message():
    record = parse_line("2026-09-01T00:00:00Z | INFO | src | CODE |   ", 6)
    assert isinstance(record, LineIssue)
    assert record.reason == "пустое поле"


def test_parse_line_unknown_level():
    record = parse_line("2026-09-01T00:00:00Z | NOTICE | src | CODE | msg", 8)
    assert isinstance(record, LineIssue)
    assert "неизвестный уровень" in record.reason


def test_parse_line_timestamp_without_utc():
    record = parse_line("2026-09-04 09:00:00 | WARN | src | CODE | msg", 9)
    assert isinstance(record, LineIssue)
    assert "UTC" in record.reason


def test_parse_line_garbage_timestamp():
    record = parse_line("not-a-date | WARN | src | CODE | msg", 10)
    assert isinstance(record, LineIssue)
    assert "неверная дата" in record.reason


def test_parse_timestamp_variants():
    assert parse_timestamp("2026-09-01T00:00:00Z") == datetime(2026, 9, 1, tzinfo=timezone.utc)
    assert parse_timestamp("2026-09-01T03:00:00+03:00") == datetime(2026, 9, 1, tzinfo=timezone.utc)
    assert parse_timestamp("2026-09-01 00:00:00", allow_naive=True) == datetime(2026, 9, 1, tzinfo=timezone.utc)


def test_parse_timestamp_empty_string():
    try:
        parse_timestamp("  ")
    except ValueError as exc:
        assert "пустая" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_iter_records_counts_sample(tmp_path):
    source = tmp_path / "sample.log"
    source.write_text(
        "\n".join(
            [
                VALID,
                "2026-09-01T00:00:00Z | INFO | src | CODE | ok",
                "2026-09-02T08:12:00Z | NOTICE | gateway | HTTP_502 | bad level",
            ]
        )
        + "\n\n",
        encoding="utf-8",
    )
    records = list(iter_records(source))
    assert len(records) == 4
    assert sum(isinstance(r, Event) for r in records) == 2
    assert [r.line_number for r in records if isinstance(r, LineIssue)] == [3, 4]
