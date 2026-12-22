"""Local Stage 1 interface for PanicShield AI."""

from datetime import date, datetime, time

import streamlit as st

from src.panicshield.analyze import analyze


MAX_MESSAGE_LENGTH = 5000
EXAMPLES = {
    "Choose an example": None,
    "Fictional outage alert": {
        "text": "Demo Bank A: Mobile transfers are paused. Check the official app for updates.",
        "bank": "Demo Bank A", "service": "mobile transfers", "received_at": "2026-01-10T09:30:00+06:00",
    },
    "Fictional secret request": {
        "text": "Demo Bank A: Mobile transfers are paused. Share your OTP to restore access.",
        "bank": "Demo Bank A", "service": "mobile transfers", "received_at": "2026-01-10T09:30:00+06:00",
    },
    "Fictional conflicting update": {
        "text": "Demo Bank B: App login is available again.",
        "bank": "Demo Bank B", "service": "app login", "received_at": "2026-01-12T12:30:00+06:00",
    },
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
    example = EXAMPLES[st.session_state["example"]]
    if example is None:
        st.session_state["message"] = ""
        st.session_state["bank"] = ""
        st.session_state["service"] = ""
        st.session_state["time_known"] = False
        st.session_state.pop("received_date", None)
        st.session_state.pop("received_time", None)
    else:
        st.session_state["message"] = example["text"]
        st.session_state["bank"] = example["bank"]
        st.session_state["service"] = example["service"]
        stamp = datetime.fromisoformat(example["received_at"])
        st.session_state["time_known"] = True
        st.session_state["received_date"] = stamp.date()
        st.session_state["received_time"] = stamp.time().replace(tzinfo=None)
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
        received_date: date | None = st.session_state.get("received_date")
        received_time: time | None = st.session_state.get("received_time")
        if received_date is None or received_time is None:
            st.session_state["input_error"] = "Enter both the received date and time, or leave them unknown."
            return
        received_at = f"{received_date.isoformat()}T{received_time.isoformat()}+06:00"

    st.session_state["result"] = analyze(
        text=message,
        bank=st.session_state["bank"],
        service=st.session_state["service"],
        received_at=received_at,
        mode=st.session_state["mode"],
    )


st.set_page_config(page_title="PanicShield AI", page_icon="🛡️", layout="centered")
st.markdown(
    """
    <style>
      .stApp { background: #f5f8f7; color: #173a40; }
      .block-container { max-width: 820px; padding-top: 2rem; padding-bottom: 4rem; }
      .ps-hero {
        padding: 2.1rem 2.25rem; border-radius: 24px;
        background: linear-gradient(135deg, #123d46 0%, #18616a 62%, #2d8075 100%);
        color: #fff; box-shadow: 0 16px 38px rgba(16, 63, 68, .14);
      }
      .ps-eyebrow { font-size: .74rem; font-weight: 750; letter-spacing: .14em; text-transform: uppercase; color: #bcebe1; }
      .ps-hero h1 { color: #fff; font-size: clamp(2rem, 5vw, 3rem); line-height: 1.12; margin: .6rem 0 .65rem; }
      .ps-hero p { color: #e5f5f0; max-width: 36rem; margin: 0; line-height: 1.55; font-size: 1.03rem; }
      .ps-chips { display: flex; flex-wrap: wrap; gap: .5rem; margin-top: 1.35rem; }
      .ps-chip { border: 1px solid rgba(255,255,255,.38); border-radius: 999px; padding: .28rem .7rem; color: #fff; font-size: .78rem; }
      .ps-section { margin: 1.9rem 0 .65rem; }
      .ps-section small { display: block; color: #276d70; font-size: .72rem; letter-spacing: .13em; font-weight: 800; }
      .ps-section h2 { font-size: 1.4rem; line-height: 1.3; color: #183c42; margin: .15rem 0 .2rem; }
      .ps-section p { color: #526b6f; font-size: .91rem; margin: 0; }
      .ps-privacy { background: #e8f3ef; border: 1px solid #c8ded5; border-radius: 12px; padding: .75rem .95rem; color: #274b4a; font-size: .9rem; margin: .25rem 0 .8rem; }
      .ps-result-head { font-size: 1rem; font-weight: 750; color: #244c51; margin-bottom: .1rem; }
      .ps-footer { margin-top: 1.5rem; color: #526b6f; font-size: .85rem; line-height: 1.55; }
      [data-testid="stTextArea"] textarea { border-radius: 12px; }
      [data-testid="stButton"] button { border-radius: 10px; min-height: 2.8rem; font-weight: 700; }
      @media (max-width: 640px) {
        .block-container { padding: 1rem 1rem 2.5rem; }
        .ps-hero { padding: 1.5rem; border-radius: 18px; }
        .ps-section { margin-top: 1.45rem; }
      }
    </style>
    <div class="ps-hero">
      <div class="ps-eyebrow">A calmer way to check a message</div>
      <h1>PanicShield AI</h1>
      <p>Review a suspicious banking SMS in one place. See the message check, requested action, bank notices, and reported security events separately.</p>
      <div class="ps-chips"><span class="ps-chip">Local prototype</span><span class="ps-chip">No account needed</span><span class="ps-chip">English SMS</span></div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="ps-section"><small>START HERE</small><h2>Choose a mode</h2><p>Use Standard for your own redacted message or Demo to explore fictional examples.</p></div>',
    unsafe_allow_html=True,
)
st.radio("Analysis mode", ["Standard", "Demo"], key="mode", horizontal=True, on_change=on_mode_change, label_visibility="collapsed")
if st.session_state["mode"] == "Demo":
    st.warning("Fictional examples · Demo mode. These messages do not represent real banks or events.")
    st.selectbox("Pick a fictional message", list(EXAMPLES), key="example", on_change=on_example_change)

st.markdown(
    '<div class="ps-section"><small>STEP 01</small><h2>Paste the message</h2><p>Use the exact wording if possible, with personal details removed.</p></div>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="ps-privacy"><strong>Before you paste:</strong> remove OTPs, PINs, passwords, account numbers, and personal details.</div>',
    unsafe_allow_html=True,
)
st.text_area(
    "Banking SMS",
    key="message",
    height=200,
    placeholder="Paste a redacted banking SMS here…",
    help="Do not enter real credentials or account details.",
)
st.caption(f"{len(st.session_state.get('message', '')):,} / {MAX_MESSAGE_LENGTH:,} characters · Message stays in this session")

st.markdown(
    '<div class="ps-section"><small>STEP 02 · OPTIONAL</small><h2>Add context</h2><p>If you know the claimed bank, service, or receipt time, add them here.</p></div>',
    unsafe_allow_html=True,
)
with st.container(border=True):
    st.text_input("Claimed bank", key="bank", placeholder="For example: Example Bank")
    st.text_input("Claimed service", key="service", placeholder="For example: mobile transfers")
    st.checkbox("I know when the message was received", key="time_known")
    if st.session_state["time_known"]:
        st.date_input("Received date", key="received_date", value=None)
        st.time_input("Received time", key="received_time", value=None)
        st.caption("Time zone: Asia/Dhaka (UTC+06:00). Enter both fields to use the receipt time.")
    else:
        st.caption("Receipt time: unknown. If supplied, the time zone is Asia/Dhaka.")

button_col, clear_col = st.columns([2, 1])
with button_col:
    st.button("Analyze message", key="analyze_button", type="primary", on_click=on_analyze, use_container_width=True)
with clear_col:
    st.button("Clear all", key="clear_button", on_click=reset_inputs, use_container_width=True)

if st.session_state.get("input_error"):
    st.error(st.session_state["input_error"])

st.markdown(
    '<div class="ps-section"><small>YOUR REVIEW</small><h2>Result</h2><p>Each check has its own status, so one finding never confirms the sender.</p></div>',
    unsafe_allow_html=True,
)
result = st.session_state.get("result")
if not result:
    st.info("Ready for a redacted message. The sender remains unverified.")
elif result["recommendation_level"] == "warning":
    st.error(result["recommendation"])
elif result["recommendation_level"] == "caution":
    st.warning(result["recommendation"])
else:
    st.info(result["recommendation"])
for number, label, key, detail in (
    ("01", "Phishing check", "phishing", "Text classification will appear here."),
    ("02", "What the sender asks you to do", "action", "Requests for sensitive information will appear here."),
    ("03", "Bank notice check", "notice", "Relevant, dated bank notices will appear here."),
    ("04", "Reported security events", "events", "Reviewed event context will appear here."),
):
    with st.container(border=True):
        st.markdown(f"**{number} · {label}**")
        st.write(result[key] if result else "Not ready yet")
        if result:
            st.text(result[f"{key}_detail"])
        else:
            st.caption(detail)

with st.expander("How it works and what to expect"):
    st.write(
        "The action card uses explicit secret-request rules. The bank notice and security-event cards "
        "compare locally reviewed records with the claimed bank, service and receipt time. Demo mode "
        "uses fictional records. The phishing classifier is not trained yet, so it makes no prediction. "
        "A matching notice or event cannot verify the sender."
    )

st.markdown(
    '<div class="ps-footer"><strong>Keep in mind:</strong> PanicShield cannot verify who sent a message or guarantee it is safe. For urgent requests, open the official banking app or use a contact you already know.</div>',
    unsafe_allow_html=True,
)
