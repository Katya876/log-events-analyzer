"""Фильтрация событий по времени, уровню и источнику."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .models import Event


@dataclass(frozen=True)
class EventFilter:
    start: datetime | None = None
    end: datetime | None = None
    level: str | None = None
    source: str | None = None

    def matches(self, event: Event) -> bool:
        if self.start is not None and event.timestamp < self.start:
            return False
        if self.end is not None and event.timestamp >= self.end:
            return False
        if self.level is not None and event.level != self.level:
            return False
        if self.source is not None and event.source != self.source:
            return False
        return True
