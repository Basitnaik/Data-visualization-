"""Application service: the single entry point every interface calls."""

from pathlib import Path

import pandas as pd

from dashboard.core.analysis import summarize
from dashboard.core.cleaning import clean_data
from dashboard.core.insights import generate_insights
from dashboard.domain.contracts import AnalysisResult
from dashboard.infrastructure.csv_loader import load_csv


def analyze_dataframe(
    df: pd.DataFrame, remove_duplicates: bool = False
) -> AnalysisResult:
    """Clean, summarise and explain a DataFrame that is already in memory."""
    cleaned, report = clean_data(df, remove_duplicates=remove_duplicates)
    summary = summarize(cleaned)
    insights = generate_insights(cleaned, summary, report)
    return AnalysisResult(
        cleaned=cleaned, cleaning=report, summary=summary, insights=insights
    )


def analyze_file(
    path: str | Path, remove_duplicates: bool = False
) -> AnalysisResult:
    """Load a CSV file and run the whole pipeline on it."""
    return analyze_dataframe(
        load_csv(path), remove_duplicates=remove_duplicates
    )
