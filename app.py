"""Local SMS classification interface for PanicShield AI."""

import streamlit as st

from src.panicshield.analyze import analyze


MAX_MESSAGE_LENGTH = 5000


def invalidate_result() -> None:
    st.session_state.pop("result", None)
    st.session_state.pop("input_error", None)


def reset_inputs() -> None:
    invalidate_result()
    st.session_state.update(message="", sender_type="Bank", bank="", operator="",
                            received_date=None, received_time=None)


def change_sender_type() -> None:
    invalidate_result()
    st.session_state.update(bank="", operator="")


def on_analyze() -> None:
    invalidate_result()
    message = st.session_state["message"].strip()
    if not message:
        st.session_state["input_error"] = "Paste a message or link first."
        return
    if len(message) > MAX_MESSAGE_LENGTH:
        st.session_state["input_error"] = "Please use 5,000 characters or fewer."
        return

    day = st.session_state["received_date"]
    clock = st.session_state["received_time"]
    if (day is None) != (clock is None):
        st.session_state["input_error"] = "Enter both date and time, or leave both blank."
        return

    received_at = f"{day.isoformat()}T{clock.isoformat()}+06:00" if day and clock else None
    mobile = st.session_state["sender_type"] == "Mobile operator"
    st.session_state["result"] = analyze(
        text=message,
        bank="" if mobile else st.session_state["bank"].strip(),
        operator=st.session_state["operator"].strip() if mobile else None,
        received_at=received_at,
    )


st.set_page_config(page_title="PanicShield AI", page_icon="🛡️", layout="centered")
st.markdown(
    """
    <style>
      .block-container { max-width: 740px; padding-top: 3.5rem; padding-bottom: 2rem; }
      [data-testid="stButton"] button { border-radius: 10px; min-height: 2.8rem; font-weight: 700; }
      [data-testid="stTextArea"] textarea { border-radius: 12px; }
      @media (max-width: 640px) {
        .block-container { padding: 2.5rem 1rem; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)
st.title("PanicShield AI")
st.write("Check a bank or SIM-related SMS in English, Bangla or Banglish.")

st.text_area(
    "Message or link",
    key="message",
    on_change=invalidate_result,
    height=150,
    placeholder="Paste the full SMS, including any link…",
)
st.caption("Remove OTPs, PINs and account numbers first. Links stay unopened.")

st.radio("Who does the SMS claim to be from?", ["Bank", "Mobile operator"],
         key="sender_type", horizontal=True, on_change=change_sender_type)
if st.session_state["sender_type"] == "Bank":
    st.text_input("Claimed bank (optional)", key="bank", placeholder="Bank name",
                  on_change=invalidate_result, max_chars=100)
else:
    st.text_input("Claimed mobile operator (optional)", key="operator",
                  placeholder="For example, Grameenphone or Robi",
                  on_change=invalidate_result, max_chars=100)
date_col, time_col = st.columns(2)
with date_col:
    st.date_input("Received date (optional)", value=None, key="received_date", on_change=invalidate_result)
with time_col:
    st.time_input("Received time (Asia/Dhaka)", value=None, key="received_time", on_change=invalidate_result)
st.caption("The model checks the message text. The sender name and receipt time provide context.")

analyze_col, clear_col = st.columns([2, 1])
with analyze_col:
    st.button("Analyze", key="analyze_button", type="primary", on_click=on_analyze, use_container_width=True)
with clear_col:
    st.button("Clear", key="clear_button", on_click=reset_inputs, use_container_width=True)

if st.session_state.get("input_error"):
    st.error(st.session_state["input_error"])

result = st.session_state.get("result")
if result:
    with st.container(border=True):
        st.subheader(result["verdict"])
        st.write(result["verdict_detail"])
        if result["action"] == "Secret disclosure requested":
            st.warning("Do not share the requested secret.")
        elif result["notice"] == "Contradicted":
            st.warning("The service claim conflicts with a reviewed bank notice.")
        mobile = st.session_state["sender_type"] == "Mobile operator"
        sender = st.session_state["operator" if mobile else "bank"].strip()
        if sender:
            st.text(("Claimed operator: " if mobile else "Claimed bank: ") + sender)
        if st.session_state["received_date"]:
            day = st.session_state["received_date"]
            clock = st.session_state["received_time"]
            st.text(f"Received: {day:%d %b %Y} at {clock:%H:%M} (Asia/Dhaka)")
