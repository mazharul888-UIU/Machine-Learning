"""Local Stage 1 interface for PanicShield AI."""

from datetime import date, time

import streamlit as st

from src.panicshield.analyze import analyze


MAX_MESSAGE_LENGTH = 5000
EXAMPLES = {
    "Choose an example": "",
    "Fictional outage alert": "Example Bank: Mobile transfers are paused today. Check the official app for updates.",
    "Fictional verification request": "Example Bank: Your account needs urgent verification. Share your code with support.",
    "Fictional service update": "Example Credit Union: App login is available again. Open the official app for details.",
}


def reset_inputs() -> None:
    """Clear every input and result, including the selected mode."""
    st.session_state["mode"] = "Standard"
    st.session_state["example"] = "Choose an example"
    st.session_state["message"] = ""
    st.session_state["bank"] = ""
    st.session_state["service"] = ""
    st.session_state["time_known"] = False
    for key in ("received_date", "received_time", "result", "input_error"):
        st.session_state.pop(key, None)


def on_mode_change() -> None:
    """Prevent content from carrying between Standard and Demo."""
    selected_mode = st.session_state["mode"]
    reset_inputs()
    st.session_state["mode"] = selected_mode


def on_example_change() -> None:
    st.session_state["message"] = EXAMPLES[st.session_state["example"]]
    st.session_state.pop("result", None)
    st.session_state.pop("input_error", None)


def on_analyze() -> None:
    message = st.session_state["message"]
    st.session_state.pop("result", None)
    st.session_state.pop("input_error", None)
    if not message.strip():
        st.session_state["input_error"] = "Please paste a redacted message first."
        return
    if len(message) > MAX_MESSAGE_LENGTH:
        st.session_state["input_error"] = (
            f"This message is too long. Please use at most {MAX_MESSAGE_LENGTH:,} characters."
        )
        return

    received_at = None
    if st.session_state["time_known"]:
        received_date: date = st.session_state["received_date"]
        received_time: time = st.session_state["received_time"]
        received_at = f"{received_date.isoformat()}T{received_time.isoformat()}+06:00"

    st.session_state["result"] = analyze(
        text=message,
        bank=st.session_state["bank"],
        service=st.session_state["service"],
        received_at=received_at,
        mode=st.session_state["mode"],
    )


st.set_page_config(page_title="PanicShield AI", layout="centered")
st.title("PanicShield AI")
st.write("Check a suspicious banking SMS for phishing cues and relevant banking context.")

st.radio("Mode", ["Standard", "Demo"], key="mode", horizontal=True, on_change=on_mode_change)
if st.session_state["mode"] == "Demo":
    st.warning("Fictional examples — Demo mode. No example represents a real bank or event.")
    st.selectbox("Example picker", list(EXAMPLES), key="example", on_change=on_example_change)

st.subheader("Message")
st.caption("Remove OTPs, PINs and account numbers before pasting a message.")
st.text_area("Banking SMS", key="message", height=180, placeholder="Paste a redacted SMS here...")
st.caption(f"Maximum {MAX_MESSAGE_LENGTH:,} characters. Your message stays in this session.")

st.subheader("Optional context")
st.text_input("Bank", key="bank", placeholder="Unknown")
st.text_input("Service", key="service", placeholder="Unknown")
st.checkbox("I know when the message was received", key="time_known")
if st.session_state["time_known"]:
    st.date_input("Received date", key="received_date")
    st.time_input("Received time", key="received_time")
    st.caption("Time zone: Asia/Dhaka (UTC+06:00)")
else:
    st.caption("Received date and time: unknown (Asia/Dhaka when supplied).")

st.button("Analyze", key="analyze_button", type="primary", on_click=on_analyze)
st.button("Clear", key="clear_button", on_click=reset_inputs)

if st.session_state.get("input_error"):
    st.error(st.session_state["input_error"])

st.subheader("Result")
result = st.session_state.get("result")
st.info(result["recommendation"] if result else "Enter a redacted message and select Analyze. Sender unverified.")
for label, key in (
    ("Phishing check", "phishing"),
    ("What the sender asks you to do", "action"),
    ("Bank notice check", "notice"),
    ("Reported security events", "events"),
):
    with st.container(border=True):
        st.markdown(f"**{label}**")
        st.write(result[key] if result else "Not ready yet")

with st.expander("How it works"):
    st.write(
        "This Stage 1 interface will later connect to a text classifier, action rules, "
        "reviewed bank notices, and reported security events. Each check will appear separately. "
        "The current version performs no analysis."
    )

st.caption(
    "Limitation: PanicShield cannot verify the sender or guarantee a message is safe. "
    "For urgent requests, use the official banking app or a contact you already know."
)
