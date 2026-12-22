"""Single entry point for future message analysis."""


def analyze(
    text: str,
    bank: str = "",
    service: str = "",
    received_at: str | None = None,
    mode: str = "Standard",
) -> dict[str, str]:
    """Return an explicit placeholder; Stage 1 does not score messages."""
    return {
        "recommendation": "Analysis is not ready yet. Sender unverified.",
        "phishing": "Not ready yet",
        "action": "Not ready yet",
        "notice": "Not ready yet",
        "events": "Not ready yet",
    }
