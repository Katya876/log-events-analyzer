"""Формирование текстовой сводки, JSON и CSV."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .models import AnalysisResult


def render_text(result: AnalysisResult) -> str:
    data = result.as_dict()
    lines = [
        "=== Анализатор журналов событий ===",
        f"Файл: {data['input']}",
        f"Фильтры: {data['filters']}",
        f"Всего строк: {data['total_lines']}",
        f"Корректных: {data['valid_lines']}",
        f"Повреждённых: {data['invalid_lines']}",
        f"После фильтрации: {data['filtered_events']}",
        "Уровни: " + (", ".join(f"{k}={v}" for k, v in data["levels"].items()) or "нет"),
        "Источники: " + (", ".join(f"{k}={v}" for k, v in data["sources"].items()) or "нет"),
        "Топ кодов ошибок:",
    ]
    if data["top_error_codes"]:
        for item in data["top_error_codes"]:
            lines.append(f"  {item['code']}: {item['count']}")
    else:
        lines.append("  нет")
    if data["invalid_line_numbers"]:
        lines.append("Номера повреждённых строк: " + ", ".join(str(n) for n in data["invalid_line_numbers"]))
    return "\n".join(lines) + "\n"


def to_json(result: AnalysisResult) -> str:
    return json.dumps(result.as_dict(), ensure_ascii=False, indent=2, sort_keys=True)


def to_csv(result: AnalysisResult) -> str:
    import io

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["section", "key", "value"])
    data = result.as_dict()
    for key in ("input", "total_lines", "valid_lines", "invalid_lines", "filtered_events"):
        writer.writerow(["summary", key, data[key]])
    for key, value in data["filters"].items():
        writer.writerow(["filter", key, value if value is not None else ""])
    for key, value in data["levels"].items():
        writer.writerow(["level", key, value])
    for key, value in data["sources"].items():
        writer.writerow(["source", key, value])
    for item in data["top_error_codes"]:
        writer.writerow(["error_code", item["code"], item["count"]])
    for number in data["invalid_line_numbers"]:
        writer.writerow(["invalid_line", number, ""])
    return buffer.getvalue()


def write_report(result: AnalysisResult, path: str | Path, fmt: str) -> None:
    content = to_json(result) if fmt == "json" else to_csv(result)
    Path(path).write_text(content, encoding="utf-8")
