"""Single offline entry point for the interface."""

from src.panicshield.claims import extract_claim
from src.panicshield.context import check_context, check_security_events
from src.panicshield.model import predict
from src.panicshield.model import load_model
from src.panicshield.multilingual import clean, is_multilingual, load_multilingual
from src.panicshield.normalize import normalize
from src.panicshield.rules import (
    detect_secret_request,
    has_payout_offer,
    is_payment_otp_notice,
    sim_warning,
)

REVIEW_LIMITS = {"english": 0.7, "multilingual": 0.6}


def _borderline_prediction(text: str) -> bool:
    """Mark low-confidence positive scores for review, without changing the model."""
    normalized = normalize(text)
    multilingual = is_multilingual(normalized)
    try:
        if multilingual:
            pipeline, manifest = load_multilingual()
            cleaned = clean(text)
        else:
            pipeline, manifest = load_model(for_inference=True)
            cleaned = normalized
        probability = pipeline.predict_proba([cleaned])[0, 1]
        return manifest["settings"]["threshold"] <= probability < REVIEW_LIMITS[
            "multilingual" if multilingual else "english"
        ]
    except (OSError, ValueError, KeyError):
        return False


def analyze(
    text: str,
    bank: str = "",
    service: str = "",
    received_at: str | None = None,
    mode: str = "Standard",
    operator: str | None = None,
) -> dict[str, str]:
    """Combine the local text check with independent rules and dated evidence."""
    if mode not in {"Standard", "Demo"}:
        raise ValueError("Unknown analysis mode")
    phishing, phishing_detail = predict(text)
    if phishing == "Possible smishing" and _borderline_prediction(text):
        phishing = "Needs review"
        phishing_detail = (
            "The classifier found a borderline signal. Verify the message through the official app "
            "or a contact you already know."
        )
    payout = has_payout_offer(text)
    mobile_warning = sim_warning(text, operator_selected=operator is not None)
    action = detect_secret_request(text)
    claim = extract_claim(text)
    if operator is not None:
        bank = ""
    notice = check_context(bank, service, received_at, claim, mode, text)
    event_service = claim["service"] if claim["status"] == "identified" else ""
    if service.strip() and event_service and service.strip().casefold() != event_service.casefold():
        event_service = ""
    events = check_security_events(bank, event_service or "", received_at, mode, text)

    verdict, detail = phishing, phishing_detail
    if phishing != "Not ready yet":
        if mobile_warning:
            verdict, detail = "Possible SIM scam", mobile_warning
        elif payout:
            verdict = "Possible scam"
            detail = "The message promises a large payout. Verify the offer with the provider directly."
        elif action["kind"] == "warning" and notice["status"] != "Contradicted" and is_payment_otp_notice(text):
            verdict = "Payment OTP notice"
            detail = (
                "The message describes a payment and warns you to keep the code private. "
                "The sender is unverified. If you did not start this payment, check your account in the official app."
            )

    if action["warning"]:
        recommendation = "Do not share the requested secret. Verify through the official app or a contact you already know."
        level = "warning"
    elif mobile_warning:
        recommendation = mobile_warning
        level = "warning"
    elif payout:
        recommendation = "Verify the payout offer directly with the provider."
        level = "warning"
    elif verdict == "Payment OTP notice":
        recommendation = detail
        level = "caution"
    elif phishing == "Possible smishing":
        recommendation = "Possible smishing. Verify the request through an independently known contact."
        level = "warning"
    elif phishing == "Needs review":
        recommendation = "The message needs review. Verify through the official app or a contact you already know."
        level = "caution"
    elif notice["status"] == "Contradicted":
        recommendation = "The service claim conflicts with a dated notice. Verify independently; the sender is unverified."
        level = "caution"
    else:
        recommendation = "No strong warning detected. Sender unverified."
        if phishing == "Not ready yet":
            recommendation += " Phishing model unavailable."
        level = "info"

    return {
        "recommendation": recommendation,
        "recommendation_level": level,
        "phishing": phishing,
        "phishing_detail": phishing_detail,
        "verdict": verdict,
        "verdict_detail": detail,
        "action": str(action["status"]),
        "action_detail": str(action["detail"]),
        "notice": notice["status"],
        "notice_detail": notice["detail"],
        "events": events["status"],
        "events_detail": events["detail"],
    }
