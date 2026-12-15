import json

import pytest

from dashboard.cli import main


def test_cli_success_prints_report(simple_path, capsys):
    assert main([str(simple_path)]) == 0

    output = capsys.readouterr().out
    assert "DATA QUALITY" in output
    assert "INSIGHTS" in output


def test_cli_missing_file_returns_one_and_prints_error(tmp_path, capsys):
    assert main([str(tmp_path / "missing.csv")]) == 1

    assert "File not found" in capsys.readouterr().err


def test_cli_duplicate_option_changes_report(students_path, capsys):
    assert main([str(students_path)]) == 0
    default_report = capsys.readouterr().out
    assert "1 found, 0 removed" in default_report

    assert main([str(students_path), "--remove-duplicates"]) == 0
    deduplicated_report = capsys.readouterr().out
    assert "1 found, 1 removed" in deduplicated_report


def test_cli_output_saves_cleaned_csv_and_report(simple_path, tmp_path, capsys):
    output_dir = tmp_path / "results"

    assert main([str(simple_path), "--output", str(output_dir)]) == 0

    assert (output_dir / "cleaned.csv").is_file()
    assert (output_dir / "report.txt").is_file()
    assert "Saved cleaned data and report" in capsys.readouterr().out


def test_cli_charts_requires_output(simple_path):
    with pytest.raises(SystemExit) as exc_info:
        main([str(simple_path), "--charts"])

    assert exc_info.value.code == 2


def test_cli_charts_saves_pngs(simple_path, tmp_path, capsys):
    output_dir = tmp_path / "results"

    assert main(
        [str(simple_path), "--output", str(output_dir), "--charts"]
    ) == 0

    chart_files = list((output_dir / "charts").glob("*.png"))
    assert chart_files
    assert all(path.read_bytes().startswith(b"\x89PNG") for path in chart_files)
    assert f"Saved {len(chart_files)} charts" in capsys.readouterr().out


def test_cli_json_requires_output(simple_path):
    with pytest.raises(SystemExit) as exc_info:
        main([str(simple_path), "--json"])

    assert exc_info.value.code == 2


def test_cli_json_option_saves_a_json_safe_report(students_path, tmp_path):
    output_dir = tmp_path / "json-results"

    assert main([str(students_path), "--output", str(output_dir), "--json"]) == 0

    report = json.loads((output_dir / "report.json").read_text(encoding="utf-8"))
    assert report["summary"]["rows"] == 7
    assert report["cleaned"][0]["enrolled_on"] == "2024-08-01T00:00:00"
    assert report["cleaned"][2]["gpa"] is None


def test_cli_rejects_rolling_window_below_two(simple_path):
    with pytest.raises(SystemExit) as exc_info:
        main([str(simple_path), "--rolling-window", "1"])

    assert exc_info.value.code == 2


def test_cli_without_arguments_uses_argparse_exit_code_two():
    with pytest.raises(SystemExit) as exc_info:
        main([])

    assert exc_info.value.code == 2
