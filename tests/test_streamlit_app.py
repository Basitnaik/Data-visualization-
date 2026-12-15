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
