"""Streamlit interface for the generic CSV analysis dashboard."""

import json

import pandas as pd
import streamlit as st
from pandas.api import types as pdt

from dashboard.application.service import analyze_dataframe
from dashboard.core.visualization import build_charts, build_custom_chart
from dashboard.domain.contracts import AnalysisResult, Chart
from dashboard.domain.errors import DashboardError
from dashboard.infrastructure.csv_loader import load_csv_bytes
from dashboard.interfaces.presenters import (
    cleaned_csv_bytes,
    profiles_to_frame,
    quality_metrics,
)

st.set_page_config(page_title="Data Explorer", layout="wide")
st.markdown(
    """
    <style>
    .block-container {
        max-width: 100%;
        padding: 1.4rem 1.6rem 2rem;
    }
    header[data-testid="stHeader"] {
        background: transparent;
    }
    [data-testid="stSidebar"] {
        border-right: 1px solid #252b36;
    }
    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1.4rem;
    }
    .workspace-kicker {
        color: #8ea6ff;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.14em;
        margin-bottom: -0.5rem;
        text-transform: uppercase;
    }
    .workspace-caption {
        color: #9aa4b2;
        margin-top: -0.8rem;
    }
    div[data-testid="stMetric"] {
        background: #131923;
        border: 1px solid #252d3a;
        border-radius: 0.65rem;
        padding: 0.75rem 1rem;
    }
    div[data-testid="stDataFrame"] {
        border: 1px solid #252d3a;
        border-radius: 0.5rem;
        overflow: hidden;
    }
    div[data-baseweb="tab-list"] {
        gap: 0.35rem;
        border-bottom: 1px solid #252d3a;
    }
    button[data-baseweb="tab"] {
        height: 2.8rem;
        padding: 0 1rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def _analyze_upload(data: bytes, remove_duplicates: bool) -> AnalysisResult:
    frame = load_csv_bytes(data)
    return analyze_dataframe(frame, remove_duplicates=remove_duplicates)


@st.cache_data(show_spinner=False)
def _load_raw_upload(data: bytes) -> pd.DataFrame:
    return load_csv_bytes(data)


@st.cache_resource(show_spinner=False)
def _cached_charts(
    data: bytes, remove_duplicates: bool, rolling_window: int | None
) -> list[Chart]:
    result = _analyze_upload(data, remove_duplicates)
    return build_charts(result, rolling_window=rolling_window)


def _filter_rows(
    frame: pd.DataFrame, search: str, column: str, column_query: str
) -> pd.DataFrame:
    filtered = frame
    search = search.strip()
    if search:
        matches = (
            filtered.astype("string")
            .apply(
                lambda values: values.str.contains(
                    search, case=False, regex=False, na=False
                )
            )
            .any(axis=1)
        )
        filtered = filtered.loc[matches]

    column_query = column_query.strip()
    if column != "All columns" and column_query:
        matches = filtered[column].astype("string").str.contains(
            column_query, case=False, regex=False, na=False
        )
        filtered = filtered.loc[matches]
    return filtered


def _table_view(
    frame: pd.DataFrame, file_name: str, export_data: bytes
) -> None:
    columns = frame.columns.tolist()
    search_column, size_column, export_column = st.columns([5, 1.3, 1.5])
    search = search_column.text_input(
        "Search all columns",
        placeholder="Search values...",
        key=f"table_search_{file_name}",
    )
    page_size = size_column.selectbox(
        "Rows per page",
        options=[25, 50, 100, 250],
        index=1,
        key=f"table_page_size_{file_name}",
    )
    export_column.download_button(
        "Export cleaned CSV",
        data=export_data,
        file_name="cleaned.csv",
        mime="text/csv",
        width="stretch",
        key=f"table_export_{file_name}",
    )

    with st.expander("Filters and visible columns"):
        filter_column, filter_value = st.columns([1, 2])
        selected_filter = filter_column.selectbox(
            "Filter column",
            options=["All columns", *columns],
            key=f"table_filter_column_{file_name}",
        )
        filter_text = filter_value.text_input(
            "Value contains",
            placeholder="Optional column-specific filter",
            key=f"table_filter_value_{file_name}",
        )
        visible_columns = st.multiselect(
            "Visible columns",
            options=columns,
            default=columns,
            key=f"table_visible_columns_{file_name}",
        )

    filtered = _filter_rows(frame, search, selected_filter, filter_text)
    total_rows = len(filtered)
    total_pages = max((total_rows + page_size - 1) // page_size, 1)
    page_key = f"table_page_{file_name}"
    page_number = min(max(st.session_state.get(page_key, 1), 1), total_pages)
    st.session_state[page_key] = page_number

    start = (page_number - 1) * page_size
    end = min(start + page_size, total_rows)
    page_frame = filtered.iloc[start:end].loc[:, visible_columns].copy()
    page_frame.index = pd.RangeIndex(start + 1, end + 1, name="Row")
    column_config = {
        column: (
            st.column_config.NumberColumn(
                column,
                format="%d" if pdt.is_integer_dtype(frame[column]) else "%,.2f",
            )
            if pdt.is_numeric_dtype(frame[column])
            else st.column_config.DateColumn(column, format="YYYY-MM-DD")
            if pdt.is_datetime64_any_dtype(frame[column])
            else None
        )
        for column in visible_columns
    }
    column_config = {
        column: config for column, config in column_config.items() if config is not None
    }

    st.caption(
        f"Showing {start + 1:,}-{end:,} of {total_rows:,} filtered rows"
        if total_rows
        else "No rows match the current search and filters."
    )
    st.dataframe(
        page_frame,
        width="stretch",
        height=590,
        column_config=column_config,
    )

    previous, page_label, next_page = st.columns([1, 2, 1])
    if previous.button(
        "← Previous",
        disabled=page_number <= 1,
        width="stretch",
        key=f"table_previous_{file_name}",
    ):
        st.session_state[page_key] = page_number - 1
        st.rerun()
    page_label.markdown(
        f"<div style='text-align:center;padding-top:.45rem'>"
        f"Page <b>{page_number}</b> of {total_pages}</div>",
        unsafe_allow_html=True,
    )
    if next_page.button(
        "Next →",
        disabled=page_number >= total_pages,
        width="stretch",
        key=f"table_next_{file_name}",
    ):
        st.session_state[page_key] = page_number + 1
        st.rerun()


st.markdown("<div class='workspace-kicker'>CSV DATA WORKSPACE</div>", unsafe_allow_html=True)
st.title("Data Explorer")
st.markdown(
    "<div class='workspace-caption'>Browse, filter, understand, and export your data.</div>",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.subheader("Files")
    uploaded = st.file_uploader("Import a CSV file", type="csv")
    remove_duplicates = st.checkbox("Remove exact duplicate rows", value=False)
    rolling_choice = st.select_slider(
        "Time-series smoothing (rolling average)",
        options=[0, *range(2, 31)],
        value=0,
        format_func=lambda value: "Off" if value == 0 else str(value),
        help=(
            "Adds a rolling-mean line to time-series charts to reduce short-term "
            "fluctuations and make the overall trend easier to see. The window "
            "counts observations after repeated dates are averaged; for example, "
            "7 uses up to 7 consecutive dates for each point."
        ),
    )

if uploaded is None:
    st.info("Import a CSV file from the sidebar to explore its contents.")
else:
    uploaded_bytes = uploaded.getvalue()
    rolling_window = rolling_choice or None
    try:
        with st.spinner("Preparing your dataset..."):
            raw_frame = _load_raw_upload(uploaded_bytes)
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

    metrics = quality_metrics(result)
    st.caption(
        f"**{uploaded.name}** · {len(raw_frame):,} source rows · "
        f"{metrics['rows']:,} analyzed rows · "
        f"{metrics['columns']} columns"
    )

    tab_names = ["Table"]
    if remove_duplicates:
        tab_names.append("Deduplicated")
    tab_names.extend(["JSON Tree", "Chart", "Statistics", "Schema", "Raw"])
    tabs = st.tabs(tab_names)
    tab_index = 0

    cleaned_export = cleaned_csv_bytes(result)
    with tabs[tab_index]:
        _table_view(raw_frame, f"source_{uploaded.name}", cleaned_export)
    tab_index += 1

    if remove_duplicates:
        with tabs[tab_index]:
            removed = result.cleaning.duplicate_rows_removed
            if removed:
                st.success(
                    f"Removed {removed:,} exact duplicate row(s). "
                    f"{len(result.cleaned):,} rows remain."
                )
            else:
                st.info(
                    "No exact duplicate rows were found; no rows were removed."
                )
            _table_view(
                result.cleaned,
                f"deduplicated_{uploaded.name}",
                cleaned_export,
            )
        tab_index += 1

    with tabs[tab_index]:
        st.caption("First 100 cleaned records in JSON format.")
        json_preview = json.loads(
            result.cleaned.head(100).to_json(orient="records", date_format="iso")
        )
        st.json(json_preview, expanded=1)
    tab_index += 1

    with tabs[tab_index]:
        profiles = result.summary.profiles
        numeric_columns = [
            profile.name for profile in profiles if profile.kind == "numeric"
        ]
        date_columns = [
            profile.name for profile in profiles if profile.kind == "datetime"
        ]
        category_columns = [
            profile.name for profile in profiles if profile.kind != "datetime"
        ]
        chart_options = ["Auto"]
        if numeric_columns:
            chart_options.append("Histogram")
        if category_columns:
            chart_options.extend(["Bar", "Pie", "Donut"])
        if date_columns and numeric_columns:
            chart_options.extend(["Line", "Area"])
        if len(numeric_columns) >= 2:
            chart_options.append("Heatmap")

        selected_chart = st.selectbox("Chart type", chart_options)
        if rolling_window is None:
            st.caption(
                "Rolling-average smoothing is off. When enabled, it reduces "
                "short-term fluctuations and makes the overall trend easier to "
                "see, using the selected number of consecutive dates."
            )
        else:
            st.caption(
                f"Rolling-average window: {rolling_window} observations. "
                "It smooths short-term fluctuations on line and area charts with "
                "date and numeric columns."
            )

        if selected_chart == "Auto":
            selected_charts = charts
        else:
            selected_charts = []
            x_column = None
            y_column = None
            if selected_chart in {"Pie", "Donut", "Bar"}:
                x_column = st.selectbox("Category column", category_columns)
                if selected_chart == "Bar":
                    value_columns = [
                        column
                        for column in numeric_columns
                        if column != x_column
                    ]
                    value_choice = st.selectbox(
                        "Bar values",
                        ["Row counts", *value_columns],
                    )
                    y_column = (
                        None if value_choice == "Row counts" else value_choice
                    )
            elif selected_chart == "Histogram":
                x_column = st.selectbox("Numeric column", numeric_columns)
            elif selected_chart in {"Line", "Area"}:
                date_column = st.selectbox("Date column", date_columns)
                value_column = st.selectbox("Numeric column", numeric_columns)
                x_column = date_column
                y_column = value_column

            chart = build_custom_chart(
                result,
                selected_chart.lower(),
                x_column=x_column,
                y_column=y_column,
                rolling_window=rolling_window,
            )
            if chart is not None:
                selected_charts = [chart]

        if selected_charts:
            for chart in selected_charts:
                st.pyplot(chart.figure, clear_figure=False)
        else:
            st.info("No chart can be created from the selected columns.")
    tab_index += 1

    with tabs[tab_index]:
        numeric_profiles = [
            profile
            for profile in result.summary.profiles
            if profile.kind == "numeric"
        ]
        if numeric_profiles:
            statistics = pd.DataFrame(
                [
                    {"column": profile.name, **profile.stats}
                    for profile in numeric_profiles
                ]
            )
            st.dataframe(statistics, width="stretch", hide_index=True)
        else:
            st.info("No numeric columns were detected.")
        if result.summary.correlation is not None:
            st.subheader("Numeric correlations")
            st.dataframe(result.summary.correlation, width="stretch")
        st.subheader("Insights")
        for insight in result.insights:
            if insight.level == "warning":
                st.warning(insight.text)
            else:
                st.info(insight.text)
    tab_index += 1

    with tabs[tab_index]:
        schema = profiles_to_frame(result.summary)
        schema.insert(
            2,
            "storage type",
            [str(result.cleaned[profile.name].dtype) for profile in result.summary.profiles],
        )
        st.dataframe(schema, width="stretch", hide_index=True)
        st.subheader("Data quality")
        st.write(
            f"{metrics['missing']:,} missing values · "
            f"{metrics['duplicates_found']:,} duplicate rows found · "
            f"{metrics['duplicates_removed']:,} removed"
        )
    tab_index += 1

    with tabs[tab_index]:
        st.caption("Original uploaded data before cleaning (first 50 rows).")
        st.dataframe(raw_frame.head(50), width="stretch", hide_index=True)
