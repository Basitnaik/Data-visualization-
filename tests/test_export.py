import json

import pandas as pd

from dashboard.application.export import result_to_dict
from dashboard.application.service import analyze_dataframe
from dashboard.cli import save_outputs


def test_result_to_dict_is_json_safe():
    result = analyze_dataframe(
        pd.DataFrame(
            {
                "observed_at": pd.to_datetime(["2025-01-01", "2025-01-02"]),
                "reading": [1.0, None],
            }
        )
    )

    converted = result_to_dict(result)
    encoded = json.dumps(converted, allow_nan=False)

    assert json.loads(encoded)["cleaned"][1]["reading"] is None


def test_save_outputs_sanitizes_text_formulas_by_default(tmp_path):
    result = analyze_dataframe(
        pd.DataFrame({"label": ["=1+1", "ordinary"], "value": [-1.0, 2.0]})
    )

    save_outputs(result, tmp_path)

    csv_text = (tmp_path / "cleaned.csv").read_text(encoding="utf-8")
    assert "'=1+1,-1.0" in csv_text
    assert "ordinary,2.0" in csv_text
