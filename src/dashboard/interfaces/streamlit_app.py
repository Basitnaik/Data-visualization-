"""Streamlit interface for the generic CSV analysis dashboard."""

import streamlit as st

from dashboard.application.service import analyze_dataframe
from dashboard.core.visualization import build_charts
from dashboard.domain.contracts import AnalysisResult, Chart
from dashboard.domain.errors import DashboardError
from dashboard.infrastructure.csv_loader import load_csv_bytes
from dashboard.interfaces.presenters import (
    cleaned_csv_bytes,
    profiles_to_frame,
    quality_metrics,
)

st.set_page_config(page_title="Data Analysis Dashboard", layout="wide")


@st.cache_data(show_spinner=False)
def _analyze_upload(data: bytes, remove_duplicates: bool) -> AnalysisResult:
    frame = load_csv_bytes(data)
    return analyze_dataframe(frame, remove_duplicates=remove_duplicates)


@st.cache_resource(show_spinner=False)
def _cached_charts(
    data: bytes, remove_duplicates: bool, rolling_window: int | None
) -> list[Chart]:
    result = _analyze_upload(data, remove_duplicates)
    return build_charts(result, rolling_window=rolling_window)


st.title("Data Analysis Dashboard")
st.write("Upload any CSV file to clean, summarize, and visualize its data.")

with st.sidebar:
    uploaded = st.file_uploader("Choose a CSV file", type="csv")
    remove_duplicates = st.checkbox("Remove exact duplicate rows", value=False)
    rolling_choice = st.select_slider(
        "Smooth time series (rolling window)",
        options=[0, *range(2, 31)],
        value=0,
    )
    show_preview = st.checkbox("Show data preview", value=False)

if uploaded is None:
    st.info("Choose a CSV file to begin.")
else:
    uploaded_bytes = uploaded.getvalue()
    rolling_window = rolling_choice or None
    try:
        result = _analyze_upload(uploaded_bytes, remove_duplicates)
        charts = _cached_charts(
            uploaded_bytes, remove_duplicates, rolling_window
        )
    except DashboardError as exc:
        st.error(str(exc))
        st.stop()
    except Exception:
        st.error("Unexpected error while analysing the file.")
        st.stop()

    overview_tab, columns_tab, charts_tab, data_tab = st.tabs(
        ["Overview", "Columns", "Charts", "Data"]
    )

    with overview_tab:
        metrics = quality_metrics(result)
        metric_columns = st.columns(len(metrics))
        labels = {
            "rows": "Rows",
            "columns": "Columns",
            "missing": "Missing values",
            "duplicates_found": "Duplicates found",
            "duplicates_removed": "Duplicates removed",
        }
        for column, (key, value) in zip(metric_columns, metrics.items()):
            column.metric(labels[key], value)

        for insight in result.insights:
            if insight.level == "warning":
                st.warning(insight.text)
            else:
                st.info(insight.text)

    with columns_tab:
        st.dataframe(profiles_to_frame(result.summary), use_container_width=True)
        if result.summary.correlation is not None:
            st.subheader("Numeric correlations")
            st.dataframe(result.summary.correlation, use_container_width=True)

    with charts_tab:
        if charts:
            for chart in charts:
                st.pyplot(chart.figure, clear_figure=False)
        else:
            st.info("There are no charts for this dataset.")

    with data_tab:
        if show_preview:
            st.dataframe(result.cleaned.head(50), use_container_width=True)
        st.download_button(
            "Download cleaned CSV",
            data=cleaned_csv_bytes(result),
            file_name="cleaned.csv",
            mime="text/csv",
        )
