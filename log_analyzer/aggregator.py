"""Агрегация статистики без хранения всех строк журнала в памяти."""

from __future__ import annotations

from collections import Counter

from .filters import EventFilter
from .models import AnalysisResult, LineIssue
from .parser import Record


class StatsAggregator:
    def __init__(self, event_filter: EventFilter | None = None, top: int = 10) -> None:
        self.filter = event_filter or EventFilter()
        self.top = top
        self.total_lines = 0
        self.valid_lines = 0
        self.invalid_lines = 0
        self.filtered_events = 0
        self.level_counts: Counter[str] = Counter()
        self.source_counts: Counter[str] = Counter()
        self.error_counts: Counter[str] = Counter()
        self.issues: list[LineIssue] = []

    def add(self, record: Record) -> None:
        self.total_lines += 1
        if isinstance(record, LineIssue):
            self.invalid_lines += 1
            self.issues.append(record)
            return
        self.valid_lines += 1
        if not self.filter.matches(record):
            return
        self.filtered_events += 1
        self.level_counts[record.level] += 1
        self.source_counts[record.source] += 1
        if record.level == "ERROR":
            self.error_counts[record.code] += 1

    def result(self, input_path: str, filters: dict[str, str | None]) -> AnalysisResult:
        ranked = sorted(self.error_counts.items(), key=lambda item: (-item[1], item[0]))
        return AnalysisResult(
            input_path=input_path,
            filters=filters,
            total_lines=self.total_lines,
            valid_lines=self.valid_lines,
            invalid_lines=self.invalid_lines,
            filtered_events=self.filtered_events,
            level_counts=self.level_counts,
            source_counts=self.source_counts,
            top_error_codes=ranked[: self.top],
            issues=self.issues,
        )
