from pathlib import Path

import pytest


def test_streamlit_app_runs_without_an_upload():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    app_path = (
        Path(__file__).parents[1]
        / "src"
        / "dashboard"
        / "interfaces"
        / "streamlit_app.py"
    )
    app = AppTest.from_file(str(app_path)).run()

    assert not app.exception


def test_streamlit_app_shows_uploaded_data_in_table_view_by_default():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    app_path = (
        Path(__file__).parents[1]
        / "src"
        / "dashboard"
        / "interfaces"
        / "streamlit_app.py"
    )
    app = AppTest.from_file(str(app_path)).run()
    app.file_uploader[0].set_value(
        (
            "sample.csv",
            b"city,temp,rain\nOslo,7.2,yes\nLima,22.4,no\nOslo,8.1,no\n",
            "text/csv",
        )
    ).run()

    assert not app.exception
    assert [tab.label for tab in app.tabs] == [
        "Table",
        "JSON Tree",
        "Chart",
        "Statistics",
        "Schema",
        "Raw",
    ]
    assert app.dataframe[0].value.shape[0] == 3


def test_duplicate_option_adds_a_separate_deduplicated_table():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    app_path = (
        Path(__file__).parents[1]
        / "src"
        / "dashboard"
        / "interfaces"
        / "streamlit_app.py"
    )
    app = AppTest.from_file(str(app_path)).run()
    app.file_uploader[0].set_value(
        (
            "duplicates.csv",
            b"city,temp\nOslo,7.2\nLima,22.4\nOslo,7.2\n",
            "text/csv",
        )
    ).run()

    assert not app.exception
    assert app.dataframe[0].value.shape[0] == 3

    app.checkbox[0].set_value(True).run()

    assert not app.exception
    assert [tab.label for tab in app.tabs][1] == "Deduplicated"
    assert app.dataframe[0].value.shape[0] == 3
    assert app.dataframe[1].value.shape[0] == 2
    assert any("Removed 1 exact duplicate" in item.value for item in app.success)
