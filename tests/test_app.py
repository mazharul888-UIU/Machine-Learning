"""Small interface smoke test using only fictional text."""

from datetime import date, time
from pathlib import Path

from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / "app.py"


def test_analyze_and_clear(monkeypatch, tmp_path) -> None:
    from src.panicshield import model

    monkeypatch.setattr(model, "MANIFEST", tmp_path / "missing.json")
    app = AppTest.from_file(str(APP)).run()
    assert not app.exception
    app.text_area(key="message").input("Fictional bank update.").run()
    app.button(key="analyze_button").click().run()
    assert not app.exception
    assert app.session_state["result"]["phishing"] == "Not ready yet"

    app.button(key="clear_button").click().run()
    assert not app.exception
    assert app.session_state["message"] == ""
    assert "result" not in app.session_state


def test_bank_and_time_clear(monkeypatch) -> None:
    from src.panicshield import analyze

    monkeypatch.setattr(analyze, "predict", lambda text: ("Possible smishing", "Example"))
    monkeypatch.setattr(analyze, "_borderline_prediction", lambda text: False)
    app = AppTest.from_file(str(APP)).run()
    app.text_area(key="message").input("Check your account.").run()
    app.text_input(key="bank").input("Example Bank").run()
    app.date_input(key="received_date").set_value(date(2026, 1, 10)).run()
    app.time_input(key="received_time").set_value(time(9, 30)).run()
    app.button(key="analyze_button").click().run()
    assert not app.exception
    assert [heading.value for heading in app.subheader] == ["Possible smishing"]
    assert any("09:30" in item.value for item in app.text)

    app.button(key="clear_button").click().run()
    assert not app.exception
    assert app.session_state["bank"] == ""
    assert app.session_state["received_date"] is None
    assert app.session_state["received_time"] is None
    assert app.session_state["message"] == ""
    assert "result" not in app.session_state


def test_message_edit_clears_stale_result():
    app = AppTest.from_file(str(APP)).run()
    app.text_area(key="message").input("Please send your OTP.").run()
    app.button(key="analyze_button").click().run()
    assert not app.exception
    assert any("Do not share" in warning.value for warning in app.warning)
    app.text_area(key="message").input("Never share your OTP.").run()
    assert "result" not in app.session_state


def test_payment_notice_with_classifier_flag(monkeypatch):
    from src.panicshield import analyze

    monkeypatch.setattr(analyze, "predict", lambda text: ("Possible smishing", "Example"))
    notice = (
        "Do NOT share your OTP or PIN with anyone. "
        "Your Wallet OTP for PAYMENT of Tk.20.00 to My Mobile is [NUMBER]. Expires in 2 min."
    )
    app = AppTest.from_file(str(APP)).run()
    app.radio(key="sender_type").set_value("Mobile operator").run()
    app.text_area(key="message").input(notice).run()
    app.button(key="analyze_button").click().run()
    assert app.subheader[0].value == "Payment OTP notice"
    assert app.session_state["result"]["phishing"] == "Possible smishing"

    app.text_area(key="message").input(notice + " Reply with your OTP.").run()
    app.button(key="analyze_button").click().run()
    assert app.subheader[0].value == "Possible SIM scam"
    assert any("Do not share" in warning.value for warning in app.warning)

    app.text_area(key="message").input(notice + " Visit [URL] to cancel.").run()
    app.button(key="analyze_button").click().run()
    assert app.subheader[0].value == "Possible smishing"


def test_borderline_prediction_requests_verification(monkeypatch):
    from src.panicshield import analyze

    monkeypatch.setattr(analyze, "predict", lambda text: ("Possible smishing", "Example"))
    monkeypatch.setattr(analyze, "_borderline_prediction", lambda text: True)
    app = AppTest.from_file(str(APP)).run()
    app.text_area(key="message").input("Your account requires a review.").run()
    app.button(key="analyze_button").click().run()
    assert app.subheader[0].value == "Needs review"
    assert "Verify" in app.session_state["result"]["recommendation"]
    assert "sender" not in app.session_state["result"]["verdict_detail"].lower()


def test_banglish_offer_with_negative_english_prediction(monkeypatch):
    from src.panicshield import analyze

    monkeypatch.setattr(analyze, "predict", lambda text: ("No phishing flag", "Unverified"))
    app = AppTest.from_file(str(APP)).run()
    app.text_area(key="message").input("klke paben 10 lakh").run()
    app.button(key="analyze_button").click().run()
    assert not app.exception
    assert [heading.value for heading in app.subheader] == ["Possible scam"]


def test_operator_switch_and_sim_warning(monkeypatch):
    from src.panicshield import analyze

    monkeypatch.setattr(analyze, "predict", lambda text: ("No phishing flag", "Unverified"))
    app = AppTest.from_file(str(APP)).run()
    app.text_input(key="bank").input("Example Bank").run()
    app.radio(key="sender_type").set_value("Mobile operator").run()
    app.text_input(key="operator").input("Example Mobile").run()
    app.text_area(key="message").input("Apnar SIM bondho hobe. OTP pathan.").run()
    app.button(key="analyze_button").click().run()
    assert not app.exception
    assert app.subheader[0].value == "Possible SIM scam"
    assert any("Example Mobile" in item.value for item in app.text)
    assert all("Example Bank" not in item.value for item in app.text)
    app.radio(key="sender_type").set_value("Bank").run()
    assert "result" not in app.session_state
    assert app.text_input(key="bank").value == ""
    app.radio(key="sender_type").set_value("Mobile operator").run()
    app.button(key="clear_button").click().run()
    assert not app.exception
    assert app.radio(key="sender_type").value == "Bank"
