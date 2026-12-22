"""Single entry point for future message analysis."""

from src.panicshield.normalize import normalize


def analyze(
    text: str,
    bank: str = "",
    service: str = "",
    received_at: str | None = None,
    mode: str = "Standard",
) -> dict[str, str]:
    """Return an explicit placeholder; Stage 1 does not score messages."""
    # The app and future training code share this cleaning boundary.
    # No normalized or raw message is returned, logged, cached, or displayed.
    normalize(text)
    return {
        "recommendation": "Analysis is not ready yet. Sender unverified.",
        "phishing": "Not ready yet",
        "action": "Not ready yet",
        "notice": "Not ready yet",
        "events": "Not ready yet",
    }
