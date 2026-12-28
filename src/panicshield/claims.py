"""Small, explicit rules for service availability claims in English SMS."""

import re


SERVICE_ALIASES = {
    "mobile transfers": (r"\bmobile transfers?\b", r"\bmobile money transfers?\b"),
    "app login": (r"\bapp log[ -]?in\b", r"\bmobile app log[ -]?in\b"),
    "card payments": (r"\bcard payments?\b",),
    "online banking": (r"\bonline banking\b",),
    "atm withdrawals": (r"\batm withdrawals?\b",),
}
_SENTENCE = re.compile(r"[.;!?\n]+")
_PAUSED = re.compile(r"\b(?:paused|suspended|unavailable|offline|down|not available|not working|cannot access|can['’]?t access)\b", re.I)
_OPERATIONAL = re.compile(r"\b(?:available again|restored|resumed|back online|working again|operational|available)\b", re.I)
_NEGATED_PAUSE = re.compile(r"\b(?:not|no longer)\s+(?:paused|suspended|down|offline)\b", re.I)
_NEGATED_AVAILABLE = re.compile(r"\b(?:not|no longer|isn['’]?t|aren['’]?t)\s+(?:available|operational|working|restored|back online)\b", re.I)
_NEGATED_UNAVAILABLE = re.compile(r"\b(?:not|no longer)\s+unavailable\b", re.I)


def extract_claim(text: str) -> dict[str, str | None]:
    """Return one stated service and state, or abstain on unclear wording."""
    found: set[tuple[str, str]] = set()
    for sentence in _SENTENCE.split(text):
        services = {
            service
            for service, patterns in SERVICE_ALIASES.items()
            if any(re.search(pattern, sentence, re.I) for pattern in patterns)
        }
        if not services:
            continue
        states: set[str] = set()
        without_negated_pause = _NEGATED_UNAVAILABLE.sub(" ", _NEGATED_PAUSE.sub(" ", sentence))
        if _PAUSED.search(without_negated_pause) or _NEGATED_AVAILABLE.search(sentence):
            states.add("paused")
        without_negated_available = _NEGATED_AVAILABLE.sub(" ", sentence)
        if _OPERATIONAL.search(without_negated_available) or _NEGATED_PAUSE.search(sentence) or _NEGATED_UNAVAILABLE.search(sentence):
            states.add("operational")
        for service in services:
            for state in states:
                found.add((service, state))

    if len(found) == 1:
        service, state = next(iter(found))
        return {"status": "identified", "service": service, "state": state, "detail": f"Text claim: {service} — {state}."}
    if len(found) > 1:
        return {"status": "unclear", "service": None, "state": None, "detail": "The text contains multiple or conflicting service claims."}
    return {"status": "unclear", "service": None, "state": None, "detail": "No clear service availability claim was found in the text."}
