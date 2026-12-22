"""Shared, deterministic text normalization for offline training and app input.

Markers are placeholders, not labels. Negation such as "never" is retained.
"""

import re


_MARKER = re.compile(r"\[(URL|EMAIL|NUMBER)\]", re.IGNORECASE)
_EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")
_URL = re.compile(
    r"(?<![\w@])(?:https?://|www\.)[^\s<>\[\]]+"
    r"|(?<![\w@])(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}(?:/[^\s<>\[\]]*)?",
    re.IGNORECASE,
)
_SECRET_WITH_DELIMITER = re.compile(
    r"\b(otp|pin|password|passcode|verification\s+code|one[- ]time\s+code)"
    r"(\s*(?::|=|#)\s*)([A-Za-z0-9_!@#$%^&*+.-]{3,})",
    re.IGNORECASE,
)
_SECRET_WITH_IS = re.compile(
    r"\b(otp|pin|password|passcode|verification\s+code|one[- ]time\s+code)"
    r"(\s+is\s+)([A-Za-z0-9_!@#$%^&*+.-]*\d[A-Za-z0-9_!@#$%^&*+.-]*)",
    re.IGNORECASE,
)
_SHORT_CODE = re.compile(r"\b(otp|pin|code)(\s+)(\d{3,})\b", re.IGNORECASE)
_PHONE_CANDIDATE = re.compile(r"(?<!\w)(?:\+?\d|\(\d{2,4}\))[\d().\s-]{6,}\d(?!\w)")
_LONG_NUMBER = re.compile(r"(?<!\w)\d{4,}(?!\w)")
_SPACE = re.compile(r"\s+")


def _mask_url(match: re.Match[str]) -> str:
    value = match.group(0)
    suffix = value[len(value.rstrip(".,;!?)}")) :]
    return "[URL]" + suffix


def _mask_phone(match: re.Match[str]) -> str:
    value = match.group(0)
    return "[NUMBER]" if sum(c.isdigit() for c in value) >= 9 else value


def _mask_secret(match: re.Match[str]) -> str:
    # A safety instruction can use a colon too: "PIN: never share it".
    if match.group(3).casefold() in {"never", "share", "reveal", "disclose", "avoid"}:
        return match.group(0)
    return match.group(1) + match.group(2) + "[NUMBER]"


def normalize(text: str) -> str:
    """Mask contact details and secret values while keeping useful wording.

    Existing [URL], [EMAIL], and [NUMBER] markers survive unchanged.
    The function does not fetch URLs, log text, or infer whether a message is safe.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    markers: list[str] = []

    def protect(match: re.Match[str]) -> str:
        markers.append(f"[{match.group(1).upper()}]")
        return f"\ue000{len(markers) - 1}\ue001"

    cleaned = _MARKER.sub(protect, text)
    cleaned = _EMAIL.sub("[EMAIL]", cleaned)
    cleaned = _URL.sub(_mask_url, cleaned)
    cleaned = _SECRET_WITH_DELIMITER.sub(_mask_secret, cleaned)
    cleaned = _SECRET_WITH_IS.sub(r"\1\2[NUMBER]", cleaned)
    cleaned = _SHORT_CODE.sub(r"\1\2[NUMBER]", cleaned)
    cleaned = _PHONE_CANDIDATE.sub(_mask_phone, cleaned)
    cleaned = _LONG_NUMBER.sub("[NUMBER]", cleaned)
    for index, marker in enumerate(markers):
        cleaned = cleaned.replace(f"\ue000{index}\ue001", marker)
    return _SPACE.sub(" ", cleaned).strip()
