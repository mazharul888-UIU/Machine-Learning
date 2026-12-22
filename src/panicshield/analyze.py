"""Single offline entry point for the interface."""

from src.panicshield.claims import extract_claim
from src.panicshield.context import check_context, check_security_events
from src.panicshield.normalize import normalize
from src.panicshield.rules import detect_secret_request


def analyze(
    text: str,
    bank: str = "",
    service: str = "",
    received_at: str | None = None,
    mode: str = "Standard",
) -> dict[str, str]:
    """Combine rule and dated-evidence results; ML remains unavailable."""
    if mode not in {"Standard", "Demo"}:
        raise ValueError("Unknown analysis mode")
    # The app and future training code share this cleaning boundary. Raw and
    # normalized input remain in memory and are never included in the result.
    normalize(text)
    action = detect_secret_request(text)
    claim = extract_claim(text)
    notice = check_context(bank, service, received_at, claim, mode, text)
    event_service = claim["service"] if claim["status"] == "identified" else ""
    if service.strip() and event_service and service.strip().casefold() != event_service.casefold():
        event_service = ""
    events = check_security_events(bank, event_service or "", received_at, mode, text)

    if action["warning"]:
        recommendation = "Do not share the requested secret. Verify through the official app or a contact you already know."
        level = "warning"
    elif notice["status"] == "Contradicted":
        recommendation = "The service claim conflicts with a dated notice. Verify independently; the sender is unverified."
        level = "caution"
    else:
        recommendation = "No strong rule warning detected. Sender unverified. Phishing model not ready yet."
        level = "info"

    return {
        "recommendation": recommendation,
        "recommendation_level": level,
        "phishing": "Not ready yet",
        "phishing_detail": "The text classifier has not been trained, so no smishing prediction is available.",
        "action": str(action["status"]),
        "action_detail": str(action["detail"]),
        "notice": notice["status"],
        "notice_detail": notice["detail"],
        "events": events["status"],
        "events_detail": events["detail"],
    }
