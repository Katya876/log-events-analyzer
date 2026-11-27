import csv
import json

from log_analyzer.models import AnalysisResult, LineIssue
from log_analyzer.output import render_text, to_csv, to_json, write_report


def build_result() -> AnalysisResult:
    return AnalysisResult(
        input_path="sample.log",
        filters={"level": "ERROR", "source": None},
        total_lines=4,
        valid_lines=3,
        invalid_lines=1,
        filtered_events=2,
        level_counts={"ERROR": 2},
        source_counts={"gateway": 2},
        top_error_codes=[("HTTP_502", 2)],
        issues=[LineIssue(4, "broken", "bad level")],
    )


def test_render_text_contains_counts_and_line_number():
    text = render_text(build_result())
    assert "Всего строк: 4" in text
    assert "Корректных: 3" in text
    assert "Повреждённых: 1" in text
    assert "HTTP_502: 2" in text
    assert "Номера повреждённых строк: 4" in text


def test_to_json_is_valid_and_sorted():
    data = json.loads(to_json(build_result()))
    assert data["total_lines"] == 4
    assert data["top_error_codes"] == [{"code": "HTTP_502", "count": 2}]
    assert data["invalid_line_numbers"] == [4]
    assert list(data) == sorted(data)


def test_to_csv_has_sections():
    rows = list(csv.reader(to_csv(build_result()).splitlines()))
    assert rows[0] == ["section", "key", "value"]
    sections = {row[0] for row in rows[1:]}
    assert {"summary", "filter", "level", "source", "error_code", "invalid_line"} <= sections


def test_write_report_writes_files(tmp_path):
    json_path = tmp_path / "report.json"
    csv_path = tmp_path / "report.csv"
    write_report(build_result(), json_path, "json")
    write_report(build_result(), csv_path, "csv")
    assert json.loads(json_path.read_text(encoding="utf-8"))["valid_lines"] == 3
    assert csv_path.read_text(encoding="utf-8").startswith("section,key,value")
