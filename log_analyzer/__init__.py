"""CLI-анализатор журналов событий (потоковая обработка, без загрузки файла в память)."""

from .aggregator import StatsAggregator
from .filters import EventFilter
from .models import AnalysisResult, Event, LineIssue
from .parser import LEVELS, iter_records, parse_line, parse_timestamp

__all__ = [
    "AnalysisResult",
    "Event",
    "EventFilter",
    "LEVELS",
    "LineIssue",
    "StatsAggregator",
    "iter_records",
    "parse_line",
    "parse_timestamp",
]
