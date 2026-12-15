"""Command-line interface: display only, no analysis logic."""

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from dashboard.application.service import analyze_file
from dashboard.application.export import cleaned_csv_bytes, result_to_dict
from dashboard.core.visualization import build_charts, save_charts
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
    parser.add_argument(
        "--charts",
        action="store_true",
        help="save charts under <output>/charts/",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="save a JSON report in the output folder",
    )
    parser.add_argument(
        "--rolling-window",
        type=_parse_rolling_window,
        metavar="N",
        help="smooth time-series charts with a rolling mean (at least 2)",
    )
    return parser


def _parse_rolling_window(value: str) -> int:
    try:
        window = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer of at least 2") from exc
    if window < 2:
        raise argparse.ArgumentTypeError("must be an integer of at least 2")
    return window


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


def save_outputs(
    result: AnalysisResult,
    folder: Path,
    sanitize: bool = True,
    include_json: bool = False,
) -> None:
    """Save cleaned data and reports to a folder."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "cleaned.csv").write_bytes(
        cleaned_csv_bytes(result, sanitize=sanitize)
    )
    (folder / "report.txt").write_text(build_report(result), encoding="utf-8")
    if include_json:
        (folder / "report.json").write_text(
            json.dumps(result_to_dict(result), indent=2, allow_nan=False),
            encoding="utf-8",
        )


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return its process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if (args.charts or args.json) and args.output is None:
        parser.error("--charts and --json require --output")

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
            save_outputs(
                result, args.output, include_json=args.json
            )
            if args.charts:
                charts = build_charts(result, rolling_window=args.rolling_window)
                paths = save_charts(charts, args.output / "charts")
        except OSError as exc:
            print(f"Error: could not save results: {exc}", file=sys.stderr)
            return 1
        print(f"\nSaved cleaned data and report to {args.output}")
        if args.charts:
            print(f"Saved {len(paths)} charts to {args.output / 'charts'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
