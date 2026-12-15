"""Command-line interface: display only, no analysis logic."""

import argparse
import sys
from pathlib import Path
from typing import Sequence

from dashboard.application.service import analyze_file
from dashboard.domain.contracts import AnalysisResult
from dashboard.domain.errors import DashboardError


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="data-dashboard",
        description="Analyse any CSV file: clean it, summarise it and "
        "explain it in plain language.",
    )
    parser.add_argument("csv_path", help="path to the CSV file")
    parser.add_argument(
        "--remove-duplicates",
        action="store_true",
        help="remove exact duplicate rows (by default they are only reported)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="folder to save the cleaned CSV and the text report",
    )
    return parser


def _format_value(value: object) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:,.2f}"
    return str(value)


def build_report(result: AnalysisResult) -> str:
    """Turn an AnalysisResult into readable text."""
    cleaning, summary = result.cleaning, result.summary
    lines = [
        "DATA QUALITY",
        f"  Rows: {cleaning.rows_before} -> {cleaning.rows_after}   "
        f"Columns: {cleaning.columns_before} -> {cleaning.columns_after}",
        f"  Duplicate rows: {cleaning.duplicate_rows_found} found, "
        f"{cleaning.duplicate_rows_removed} removed",
        f"  Missing values: {cleaning.total_missing}",
        "",
        "COLUMNS",
    ]
    for profile in summary.profiles:
        lines.append(
            f"  {profile.name} [{profile.kind}]  values={profile.count}  "
            f"missing={profile.missing}  unique={profile.unique}"
        )
        for key, value in profile.stats.items():
            if key == "top_values":
                text = ", ".join(f"{name} ({count})" for name, count in value.items())
                lines.append(f"      top: {text}")
            else:
                lines.append(f"      {key}: {_format_value(value)}")

    if summary.correlation is not None:
        lines += ["", "CORRELATION (numeric columns)"]
        lines += ["  " + row for row in summary.correlation.to_string().splitlines()]

    lines += ["", "INSIGHTS"]
    for insight in result.insights:
        marker = "!" if insight.level == "warning" else "-"
        lines.append(f"  {marker} {insight.text}")
    return "\n".join(lines)


def save_outputs(result: AnalysisResult, folder: Path) -> None:
    """Save cleaned data and a text report to a folder."""
    folder.mkdir(parents=True, exist_ok=True)
    result.cleaned.to_csv(folder / "cleaned.csv", index=False)
    (folder / "report.txt").write_text(build_report(result), encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return its process exit code."""
    args = build_parser().parse_args(argv)
    try:
        result = analyze_file(
            args.csv_path, remove_duplicates=args.remove_duplicates
        )
    except DashboardError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(build_report(result))

    if args.output:
        try:
            save_outputs(result, args.output)
        except OSError as exc:
            print(f"Error: could not save results: {exc}", file=sys.stderr)
            return 1
        print(f"\nSaved cleaned data and report to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
