"""Парсер строк журнала и потоковое чтение файла."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Union

from .models import Event, LineIssue

LEVELS = ("TRACE", "DEBUG", "INFO", "WARN", "ERROR")
Record = Union[Event, LineIssue]


def parse_timestamp(value: str, *, allow_naive: bool = False) -> datetime:
    """Разобрать ISO-8601 метку времени и вернуть UTC datetime.

    Для строк журнала требуется явное указание UTC (Z или +00:00).
    Для параметров CLI наивные значения трактуются как UTC.
    """
    text = value.strip()
    if not text:
        raise ValueError("пустая метка времени")
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"неверная дата {value!r}") from exc
    if parsed.tzinfo is None:
        if not allow_naive:
            raise ValueError(f"метка времени без UTC {value!r}")
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def parse_line(line: str, line_number: int) -> Record:
    """Разобрать одну строку; вернуть Event или LineIssue с номером строки."""
    raw = line.rstrip("\n").rstrip("\r")
    parts = [part.strip() for part in raw.split("|")]
    if len(parts) != 5:
        return LineIssue(line_number, raw, f"ожидалось 5 полей, получено {len(parts)}")
    timestamp, level, source, code, message = parts
    if any(not part for part in parts):
        return LineIssue(line_number, raw, "пустое поле")
    if level not in LEVELS:
        return LineIssue(line_number, raw, f"неизвестный уровень {level!r}")
    try:
        parsed_time = parse_timestamp(timestamp)
    except ValueError as exc:
        return LineIssue(line_number, raw, str(exc))
    return Event(parsed_time, level, source, code, message, line_number)


def iter_records(path: str | Path) -> Iterator[Record]:
    """Читать файл построчно; в памяти не остаётся содержимое файла."""
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for number, line in enumerate(handle, start=1):
            yield parse_line(line, number)
