"""Transparent safety cues, independent of any future ML prediction."""

import re


_SECRET = re.compile(r"\b(otp|pin|password|passcode|one[- ]time (?:password|code)|verification code)\b", re.I)
_REQUEST = re.compile(r"\b(send|share|provide|enter|submit|tell|give|type|disclose|reply with|confirm|verify)\b", re.I)
_NEGATED = re.compile(r"(?:never|do not|don['’]?t|must not|should not|no need to|avoid)\s+(?:\w+\s+){0,2}$", re.I)
_NEVER_ASK = re.compile(r"(?:we|banks?|staff)\s+(?:will\s+)?never\s+ask\s+(?:you\s+)?to\s+$", re.I)
_CLAUSE = re.compile(r"[.;!?\n]+")


def detect_secret_request(text: str) -> dict[str, str | bool]:
    """Distinguish a secret request from advice not to share a secret.

    Mixed messages retain the request warning. No cue is never a safety verdict.
    Only secret *types* are returned; secret values and source text are omitted.
    """
    requested: set[str] = set()
    warned = False
    for clause in _CLAUSE.split(text):
        secret_matches = list(_SECRET.finditer(clause))
        if not secret_matches:
            continue
        for action in _REQUEST.finditer(clause):
            prefix = clause[max(0, action.start() - 35) : action.start()]
            if _NEGATED.search(prefix) or _NEVER_ASK.search(prefix):
                warned = True
            else:
                following = next((match for match in secret_matches if 0 <= match.start() - action.end() <= 55), None)
                preceding = next((match for match in reversed(secret_matches) if 0 <= action.start() - match.end() <= 55), None)
                nearest = following or preceding
                if nearest:
                    requested.add(nearest.group(1).upper())
        if re.search(r"\b(?:never|do not|don['’]?t|must not|should not)\b", clause, re.I):
            warned = True

    if requested:
        names = ", ".join(sorted(requested))
        return {"kind": "request", "warning": True, "status": "Secret disclosure requested", "detail": f"The message asks for: {names}. Do not disclose it."}
    if warned:
        return {"kind": "warning", "warning": False, "status": "Safety warning found", "detail": "The text warns against sharing a secret; no separate disclosure request was identified."}
    return {"kind": "none", "warning": False, "status": "No secret-request cue identified", "detail": "This does not establish that the message is safe or genuine."}
