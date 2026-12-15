# Architecture

The dashboard processes arbitrary CSV tables through one shared pipeline.
Interfaces render results; they do not implement cleaning or analysis rules.

## Layers and dependency direction

```text
CLI and interfaces
        |
        v
Application service and exports
        |
        +------> Core (cleaning, analysis, insights, charts)
        |
        +------> Infrastructure (CSV loading)
                    |
                    v
                  Domain
```

The core and domain must not import `argparse`, `streamlit`, `tkinter`,
`dashboard.cli`, or `dashboard.interfaces`. `tests/test_architecture.py`
enforces this boundary.

## Pipeline

```mermaid
flowchart LR
    FILE[CSV path or upload bytes] --> LOAD[CSV loader]
    LOAD --> SERVICE[Application service]
    SERVICE --> CLEAN[Clean and report]
    CLEAN --> PROFILE[Profile columns and correlations]
    PROFILE --> INSIGHT[Generate rule-based insights]
    PROFILE --> CHARTS[Build charts on request]
    INSIGHT --> RESULT[AnalysisResult]
    CHARTS --> RESULT
    RESULT --> CLI[CLI]
    RESULT --> WEB[Streamlit]
```

`analyze_file` loads a CSV and delegates to `analyze_dataframe`. The latter
returns an `AnalysisResult` containing cleaned data, a `CleaningReport`, a
`DatasetSummary`, and explainable insights. Charts are generated separately
when requested.

## Key decisions

- **Shared core:** CLI and web results use the same cleaning, profiling, and
  insight functions.
- **Do not silently destroy or invent data:** missing values are reported and
  never filled. Exact duplicates are kept unless the caller opts in to removal.
- **Explainable analysis:** insights use named thresholds and fixed rules;
  correlations are not described as causal.
- **CSV output safety:** formula-like text is escaped on CSV export by default;
  numeric cells remain unchanged.
- **Explicit failures:** expected input problems use `DashboardError`
  subclasses. Adapters display those errors; they do not return empty success
  results.
- **Privacy:** uploaded data is processed in memory, raw rows are not shown by
  default, and the dashboard does not log dataset contents.
- **Backend-independent charts:** chart figures are built directly with
  Matplotlib `Figure`, not `pyplot`, so chart generation does not open GUI
  windows.

## Adding an insight rule

1. Add a named threshold or other fixed rule near the constants in
   `core/insights.py`.
2. Implement a small helper that returns `Insight` objects from the supplied
   profiles, cleaned data, or cleaning report.
3. Add the helper to `generate_insights` in the desired reading order.
4. Add a focused test with a small, domain-neutral DataFrame that demonstrates
   both the triggering and non-triggering case.

Do not hard-code column names or infer causes from correlation.

## Adding a chart type

1. Add chart construction to `core/visualization.py` and describe it with the
   `Chart` contract.
2. Use `Figure` and `Figure.subplots()`; do not use `matplotlib.pyplot`.
3. Set a title and axis labels, handle missing or insufficient data, and skip
   identifier-like columns where appropriate.
4. Preserve chart ordering and the `MAX_CHARTS` limit.
5. Test the chart kind and relevant data behavior, then verify PNG output with
   `save_charts`.

## Validation

Run the complete suite with `python -m pytest`. Tests cover loading, cleaning,
analysis, insights, charts, CLI behavior, presenters, exports, and the
architecture boundary. The optional Streamlit smoke test runs when Streamlit
is installed.
