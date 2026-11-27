"""Модели данных: событие, повреждённая строка и результат анализа."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class Event:
    timestamp: datetime
    level: str
    source: str
    code: str
    message: str
    line_number: int


@dataclass(frozen=True)
class LineIssue:
    line_number: int
    raw: str
    reason: str


@dataclass
class AnalysisResult:
    input_path: str
    filters: dict[str, str | None]
    total_lines: int = 0
    valid_lines: int = 0
    invalid_lines: int = 0
    filtered_events: int = 0
    level_counts: Counter[str] = field(default_factory=Counter)
    source_counts: Counter[str] = field(default_factory=Counter)
    top_error_codes: list[tuple[str, int]] = field(default_factory=list)
    issues: list[LineIssue] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        """Детерминированное представление для JSON/CSV."""
        return {
            "input": self.input_path,
            "filters": dict(sorted(self.filters.items())),
            "total_lines": self.total_lines,
            "valid_lines": self.valid_lines,
            "invalid_lines": self.invalid_lines,
            "filtered_events": self.filtered_events,
            "levels": dict(sorted(self.level_counts.items())),
            "sources": dict(sorted(self.source_counts.items())),
            "top_error_codes": [
                {"code": code, "count": count} for code, count in self.top_error_codes
            ],
            "invalid_line_numbers": [issue.line_number for issue in self.issues],
        }
