import io
import json
from pathlib import Path

import pytest

from log_analyzer.cli import parse_args, run

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "logs_events_sample.log"


def invoke(argv, capsys=None):
    namespace, start, end = parse_args(argv)
    stdout = io.StringIO()
    code = run(namespace, start, end, stdout=stdout)
    stderr = capsys.readouterr().err if capsys is not None else ""
    return code, stdout.getvalue(), stderr, namespace


def test_full_sample_default(tmp_path, capsys):
    code, out, err, _ = invoke(["--input", str(SAMPLE)], capsys)
    assert code == 0
    assert "Корректных: 1200" in out
    assert "Повреждённых: 9" in out
    assert "Номера повреждённых строк: 36, 161, 281, 411, 551, 691, 831, 971, 1111" in out
    assert err == ""


def test_json_report_file(tmp_path, capsys):
    target = tmp_path / "report.json"
    code, out, _, _ = invoke(
        ["-i", str(SAMPLE), "--format", "json", "-o", str(target)], capsys
    )
    assert code == 0
    assert f"Отчёт сохранён: {target}" in out
    data = json.loads(target.read_text(encoding="utf-8"))
    assert data["valid_lines"] == 1200
    assert data["invalid_lines"] == 9
    assert data["top_error_codes"]


def test_csv_report_file(tmp_path, capsys):
    target = tmp_path / "report.csv"
    code, _, _, _ = invoke(["-i", str(SAMPLE), "--format", "csv", "-o", str(target)], capsys)
    assert code == 0
    assert target.read_text(encoding="utf-8").startswith("section,key,value")


def test_combined_filters(tmp_path, capsys):
    code, out, _, _ = invoke(
        [
            "-i", str(SAMPLE),
            "--from", "2026-09-01T00:00:00Z",
            "--to", "2026-09-01T06:00:00Z",
            "--level", "ERROR",
            "--source", "payment-worker",
            "--top", "2",
        ],
        capsys,
    )
    assert code == 0
    assert "Уровни: ERROR=" in out
    assert "Источники: payment-worker=" in out
    assert "Уровни: INFO" not in out


def test_top_zero_disables_error_codes(capsys):
    code, out, _, _ = invoke(["-i", str(SAMPLE), "--top", "0"], capsys)
    assert code == 0
    assert "Топ кодов ошибок:\n  нет" in out


def test_json_to_stdout_without_output(capsys):
    code, out, _, _ = invoke(["-i", str(SAMPLE), "--format", "json"], capsys)
    assert code == 0
    assert '"valid_lines": 1200' in out


def test_missing_file(tmp_path, capsys):
    code, _, err, _ = invoke(["-i", str(tmp_path / "absent.log")], capsys)
    assert code == 3
    assert "файл не найден" in err


def test_directory_instead_of_file(tmp_path, capsys):
    code, _, err, _ = invoke(["-i", str(tmp_path)], capsys)
    assert code == 3
    assert "не файл" in err


def test_empty_file(tmp_path, capsys):
    empty = tmp_path / "empty.log"
    empty.write_text("", encoding="utf-8")
    code, out, _, _ = invoke(["-i", str(empty)], capsys)
    assert code == 0
    assert "Всего строк: 0" in out
    assert "Корректных: 0" in out


def test_only_invalid_lines(tmp_path, capsys):
    broken = tmp_path / "broken.log"
    broken.write_text("bad one\nbad two\n\n", encoding="utf-8")
    code, out, _, _ = invoke(["-i", str(broken)], capsys)
    assert code == 0
    assert "Корректных: 0" in out
    assert "Повреждённых: 3" in out
    assert "Номера повреждённых строк: 1, 2, 3" in out


def test_invalid_from_date(capsys):
    with pytest.raises(SystemExit) as exc:
        invoke(["-i", str(SAMPLE), "--from", "yesterday"], capsys)
    assert exc.value.code == 2


def test_invalid_level(capsys):
    with pytest.raises(SystemExit) as exc:
        invoke(["-i", str(SAMPLE), "--level", "FATAL"], capsys)
    assert exc.value.code == 2


def test_negative_top(capsys):
    with pytest.raises(SystemExit) as exc:
        invoke(["-i", str(SAMPLE), "--top", "-1"], capsys)
    assert exc.value.code == 2


def test_output_with_text_format(capsys):
    with pytest.raises(SystemExit) as exc:
        invoke(["-i", str(SAMPLE), "--format", "text", "-o", "out.txt"], capsys)
    assert exc.value.code == 2


def test_from_not_earlier_than_to(capsys):
    with pytest.raises(SystemExit) as exc:
        invoke(
            ["-i", str(SAMPLE), "--from", "2026-09-02T00:00:00Z", "--to", "2026-09-01T00:00:00Z"],
            capsys,
        )
    assert exc.value.code == 2


def test_large_file_is_processed_line_by_line(tmp_path, capsys):
    big = tmp_path / "big.log"
    with big.open("w", encoding="utf-8") as handle:
        for index in range(20000):
            handle.write(
                f"2026-09-01T00:00:{index % 60:02d}Z | INFO | src | CODE_{index % 7} | msg\n"
            )
    code, out, _, _ = invoke(["-i", str(big), "--top", "3"], capsys)
    assert code == 0
    assert "Всего строк: 20000" in out
    assert "Корректных: 20000" in out
