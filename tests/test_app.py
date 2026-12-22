"""Small interface smoke test using only fictional text."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / "app.py"


def test_analyze_and_clear() -> None:
    app = AppTest.from_file(str(APP)).run()
    assert not app.exception
    app.text_area(key="message").input("Fictional bank update.").run()
    app.button(key="analyze_button").click().run()
    assert not app.exception
    assert app.session_state["result"]["phishing"] == "Not ready yet"
    assert app.session_state["result"]["events"] == "Not ready yet"

    app.button(key="clear_button").click().run()
    assert not app.exception
    assert app.session_state["message"] == ""
    assert app.session_state["mode"] == "Standard"
    assert "result" not in app.session_state


def test_demo_picker_and_unknown_receipt_time() -> None:
    app = AppTest.from_file(str(APP)).run()
    app.radio(key="mode").set_value("Demo").run()
    assert not app.exception
    app.selectbox(key="example").select("Fictional outage alert").run()
    assert app.session_state["message"].startswith("Example Bank:")

    app.checkbox(key="time_known").check().run()
    app.button(key="analyze_button").click().run()
    assert not app.exception
    assert "Enter both the received date and time" in app.session_state["input_error"]

    app.button(key="clear_button").click().run()
    assert app.session_state["mode"] == "Standard"
    assert app.session_state["message"] == ""
    assert "input_error" not in app.session_state
