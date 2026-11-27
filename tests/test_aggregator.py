from datetime import datetime, timezone

from log_analyzer.aggregator import StatsAggregator
from log_analyzer.filters import EventFilter
from log_analyzer.models import LineIssue


def make_event(level="ERROR", source="gateway", code="HTTP_502", minute=0):
    from log_analyzer.models import Event

    return Event(
        datetime(2026, 9, 1, 0, minute, tzinfo=timezone.utc),
        level,
        source,
        code,
        "msg",
        minute + 1,
    )


def test_counts_valid_invalid_and_filtered():
    agg = StatsAggregator(EventFilter(level="ERROR"))
    agg.add(make_event("ERROR", minute=1))
    agg.add(make_event("INFO", code="OK", minute=2))
    agg.add(LineIssue(3, "broken", "bad level"))
    result = agg.result("log", {})
    assert (result.total_lines, result.valid_lines, result.invalid_lines) == (3, 2, 1)
    assert result.filtered_events == 1
    assert result.level_counts == {"ERROR": 1}
    assert result.source_counts == {"gateway": 1}
    assert result.issues[0].line_number == 3


def test_top_error_codes_sorted_by_count_then_code():
    agg = StatsAggregator()
    for code, count in (("B", 2), ("A", 2), ("C", 3), ("D", 1)):
        for _ in range(count):
            agg.add(make_event(code=code))
    result = agg.result("log", {})
    assert result.top_error_codes == [("C", 3), ("A", 2), ("B", 2), ("D", 1)]


def test_top_zero_returns_empty_list():
    agg = StatsAggregator(top=0)
    agg.add(make_event())
    assert agg.result("log", {}).top_error_codes == []


def test_non_error_codes_are_not_counted():
    agg = StatsAggregator()
    agg.add(make_event(level="INFO", code="OK"))
    assert agg.result("log", {}).top_error_codes == []


def test_as_dict_is_sorted_and_serializable():
    agg = StatsAggregator()
    agg.add(make_event(level="ERROR", source="z-source", code="Z"))
    agg.add(make_event(level="INFO", source="a-source", code="A"))
    data = agg.result("log", {"level": None}).as_dict()
    assert list(data["levels"]) == ["ERROR", "INFO"]
    assert list(data["sources"]) == ["a-source", "z-source"]
    assert list(data["filters"]) == ["level"]
