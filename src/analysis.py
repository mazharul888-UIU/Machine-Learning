"""Application analysis boundary.

The functions in this module are deliberately small until the training pipeline
is implemented. The interface can call this boundary now, and a trained model
can be connected later without redesigning the Streamlit page.
"""


def _detect_secret_request(text: str) -> bool:
    """Very small temporary cue for interface testing, not an ML result."""
    lowered = text.lower()
    request_words = ("send", "share", "provide", "enter", "tell", "submit")
    secret_words = ("otp", "one-time password", "pin", "password", "passcode")
    return any(word in lowered for word in request_words) and any(word in lowered for word in secret_words)


def analyze_message(
    text: str,
    bank: str = "",
    service: str = "",
    received_at: str | None = None,
    timezone: str = "Unknown",
) -> dict[str, str | bool]:
    """Return the stable result shape used by the interface.

    The text model and notice lookup are intentionally unavailable in this
    phase. The temporary secret cue exists only to demonstrate the UI flow and
    is explicitly not a trained prediction.
    """
    secret_request = _detect_secret_request(text)
    return {
        "recommendation": (
            "Do not disclose secrets. Verify this request independently."
            if secret_request
            else "No model result is available yet. Treat the sender as unverified."
        ),
        "text_result": "Not available — the ML model has not been trained.",
        "action_result": (
            "Temporary interface cue: possible request for a secret."
            if secret_request
            else "No temporary secret-request cue detected."
        ),
        "notice_result": "Not checked — reviewed notice matching is not implemented yet.",
        "notice_detail": "Bank, service, time, and timezone are collected for the next phase.",
        "secret_warning": (
            "Safety rule preview: this message appears to ask for an OTP, PIN, password, or passcode."
            if secret_request
            else ""
        ),
    }
