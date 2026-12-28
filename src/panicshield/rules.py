"""Message safety cues independent of the English text classifier."""

import re

from src.panicshield.normalize import normalize


_SIM = re.compile(r"\b(?:sim|simcard|sim card|mobile number)\b|সিম|মোবাইল নম্বর", re.I)
_SIM_ACTION = re.compile(
    r"\b(?:block(?:ed)?|deactivat\w*|disconnect\w*|suspend\w*|verify|verification|"
    r"re[- ]?register\w*|registration|kyc|activate|activation|update|upgrade|"
    r"bondho|bondha|bandho|bondo|jachai|jachei|nibondhon|chalu)\b"
    r"|বন্ধ|ব্লক|যাচাই|নিবন্ধন|রেজিস্ট্রেশন|সক্রিয়|চালু|আপডেট|ভেরিফাই", re.I
)
_SIM_SECRET = re.compile(r"\b(?:otp|pin|password|nid|verification code)\b|ওটিপি|পিন|পাসওয়ার্ড|এনআইডি|জাতীয় পরিচয়পত্র", re.I)
_SHARE = re.compile(
    r"\b(?:send|share|provide|submit|reply|give|enter|tell|pathan|pathaben|din|den|"
    r"bolun|dao|diye|janan|dite|share korun)\b|পাঠান|পাঠিয়ে|দিন|দেন|বলুন|জানান|দিতে|শেয়ার|দিয়ে", re.I
)
_PROHIBITION = re.compile(
    r"\b(?:do not|never|don't|avoid|korben na|dib[ae]n na|deben na|dien na|"
    r"diye na|bolben na|pathaben na|na deya)\b|কখনো|কখনও|দেবেন না|দিবেন না|করবেন না|পাঠাবেন না|বলবেন না", re.I
)


def sim_warning(text: str, *, operator_selected: bool) -> str | None:
    """Identify a request for credentials or a link tied to a SIM action."""
    cleaned = normalize(text)
    if not operator_selected and not _SIM.search(cleaned):
        return None
    for clause in re.split(r"[.!?;।\n]+|\b(?:but|however|kintu)\b|কিন্তু", text, flags=re.I):
        if _PROHIBITION.search(clause):
            continue
        if _SIM_SECRET.search(clause) and _SHARE.search(clause):
            return "The message asks for a code or identity detail. Verify directly with your mobile operator."
    if _SIM_ACTION.search(cleaned) and "[URL]" in cleaned and not _PROHIBITION.search(cleaned):
        return "The message links a SIM or account update to a web address. Check with your mobile operator."
    return None


_LARGE_AMOUNT = re.compile(
    r"(?<!\w)(?:[0-9০-৯]+|ek|dui|tin|pach|panch|dosh|das|এক|দুই|তিন|পাঁচ|দশ)"
    r"\s*(?:la(?:kh|c|k)s?|crores?|koti|লাখ|লক্ষ|কোটি)(?!\w)", re.I
)
_PAYOUT = re.compile(
    r"\b(?:pa(?:b|v)(?:en|in|e|a)|pach(?:ch)?en|jite(?:chen|sen|cho)|"
    r"jitsen|jitse|jiten|won|win|claim|receive|prize|lottery|jackpot)\b"
    r"|পাবেন|পাবে|পাচ্ছেন|জিতেছেন|জিতেছে|পুরস্কার|লটারি", re.I
)
_ORDINARY_PAYMENT = re.compile(
    r"\b(?:loan|salary|beton|installment|emi|limit|balance|interest|refund|deposit|"
    r"invoice|repayment|baki|paben\s+na|not\s+receive|did\s+not\s+win)\b"
    r"|ঋণ|লোন|বেতন|কিস্তি|সুদ|জমা|পাবেন\s+না|জিতেননি", re.I
)


def has_payout_offer(text: str) -> bool:
    """Flag a large promised payout in the same clause, including Banglish variants."""
    for clause in re.split(r"[.!?;।\n]+", text):
        if _LARGE_AMOUNT.search(clause) and _PAYOUT.search(clause) and not _ORDINARY_PAYMENT.search(clause):
            return True
    return False


_SECRET = re.compile(r"\b(otp|pin|password|passcode|one[- ]time (?:password|code)|verification code)\b", re.I)
_REQUEST = re.compile(r"\b(send|share|provide|enter|submit|tell|give|type|disclose|reply with|confirm|verify)\b", re.I)
_NEGATED = re.compile(r"(?:never|do not|don['’]?t|must not|should not|no need to|avoid)\s+(?:\w+\s+){0,2}$", re.I)
_NEVER_ASK = re.compile(r"(?:we|banks?|staff)\s+(?:will\s+)?never\s+ask\s+(?:you\s+)?to\s+$", re.I)
_CLAUSE = re.compile(r"[.;!?\n]+|\b(?:but|however|instead)\b", re.I)
_ASK_FOR = re.compile(r"\b(?:need|require|request|ask for|reply with)\s+(?:your|the|a)\s*$", re.I)

_PAYMENT_OTP_NOTICE = re.compile(
    r"(?:do not|never|don't) share (?:your )?otp(?: or pin)?(?: with anyone)?[.!] "
    r"your (?:[a-z][a-z0-9]* )?otp for payment of (?:tk\.?|bdt) ?\d+(?:\.\d{1,2})?"
    r"(?: to [a-z0-9]+(?: [a-z0-9]+){0,3})? is (?:\[number\]|\d{4,8})"
    r"(?:\. expires in \d+ min(?:ute)?s?)?\.?",
    re.I,
)


def is_payment_otp_notice(text: str) -> bool:
    """Require a complete payment notice so extra instructions cannot be ignored."""
    return _PAYMENT_OTP_NOTICE.fullmatch(" ".join(text.split())) is not None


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
        for secret in secret_matches:
            prefix = clause[:secret.start()]
            request = _ASK_FOR.search(prefix)
            if request and not re.search(r"\b(?:never|do not|don['’]?t|no|not)\b", prefix):
                requested.add(secret.group(1).upper())
        for action in _REQUEST.finditer(clause):
            prefix = clause[max(0, action.start() - 35) : action.start()]
            if _NEGATED.search(prefix) or _NEVER_ASK.search(prefix):
                warned = True
            else:
                following = next((match for match in secret_matches if 0 <= match.start() - action.end() <= 55), None)
                preceding = next((match for match in reversed(secret_matches)
                                  if re.fullmatch(r"\s+(?:must be |should be |please )?", clause[match.end():action.start()])), None)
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
