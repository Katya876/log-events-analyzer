"""Command-line интерфейс анализатора журналов."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime

from .aggregator import StatsAggregator
from .filters import EventFilter
from .output import render_text, to_csv, to_json, write_report
from .parser import LEVELS, iter_records, parse_timestamp

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_FILE = 3


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="log-analyzer",
        description="Потоковый анализ журнала событий: timestamp | level | source | eventCode | message",
    )
    parser.add_argument("-i", "--input", required=True, help="путь к файлу журнала")
    parser.add_argument("--from", dest="from_", metavar="ISO8601", help="начало интервала включительно")
    parser.add_argument("--to", dest="to", metavar="ISO8601", help="конец интервала исключительно")
    parser.add_argument("--level", choices=LEVELS, help="уровень события")
    parser.add_argument("--source", help="источник события (точное совпадение)")
    parser.add_argument("--top", type=int, default=10, help="количество кодов ошибок в топе (по умолчанию 10)")
    parser.add_argument("--format", choices=("text", "json", "csv"), default="text", help="формат отчёта")
    parser.add_argument("-o", "--output", help="путь к файлу отчёта (для json/csv)")
    return parser


def parse_args(argv: list[str] | None = None) -> tuple[argparse.Namespace, datetime | None, datetime | None]:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.top < 0:
        parser.error("--top должен быть неотрицательным")
    if args.output and args.format == "text":
        parser.error("--output можно использовать только с --format json или csv")

    def convert(value: str | None, label: str) -> datetime | None:
        if value is None:
            return None
        try:
            return parse_timestamp(value, allow_naive=True)
        except ValueError as exc:
            parser.error(f"{label}: {exc}")
        return None  # pragma: no cover

    start = convert(args.from_, "--from")
    end = convert(args.to, "--to")
    if start is not None and end is not None and start >= end:
        parser.error("--from должен быть раньше --to")
    return args, start, end


def run(args: argparse.Namespace, start: datetime | None, end: datetime | None, stdout=None) -> int:
    stdout = stdout or sys.stdout
    path = args.input
    if not os.path.exists(path):
        print(f"ОШИБКА: файл не найден: {path}", file=sys.stderr)
        return EXIT_FILE
    if not os.path.isfile(path):
        print(f"ОШИБКА: это не файл: {path}", file=sys.stderr)
        return EXIT_FILE

    event_filter = EventFilter(start=start, end=end, level=args.level, source=args.source)
    aggregator = StatsAggregator(event_filter, top=args.top)
    try:
        for record in iter_records(path):
            aggregator.add(record)
    except OSError as exc:
        print(f"ОШИБКА чтения файла: {exc}", file=sys.stderr)
        return EXIT_FILE

    filters = {
        "from": start.isoformat() if start else None,
        "to": end.isoformat() if end else None,
        "level": args.level,
        "source": args.source,
        "top": str(args.top),
    }
    result = aggregator.result(path, filters)
    stdout.write(render_text(result))

    if args.output:
        write_report(result, args.output, args.format)
        print(f"Отчёт сохранён: {args.output}", file=stdout)
    elif args.format == "json":
        stdout.write(to_json(result) + "\n")
    elif args.format == "csv":
        stdout.write(to_csv(result))
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    args, start, end = parse_args(argv)
    return run(args, start, end)
