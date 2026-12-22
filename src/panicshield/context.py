"""Offline comparison with dated, locally curated evidence."""

import csv
from datetime import datetime
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]
NOTICE_FILES = {
    "Standard": ROOT / "data" / "curated" / "notices.csv",
    "Demo": ROOT / "data" / "examples" / "demo_notices.csv",
}
EVENT_FILES = {
    "Standard": ROOT / "data" / "curated" / "security_events.csv",
    "Demo": ROOT / "data" / "examples" / "demo_security_events.csv",
}


def _time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None and parsed.utcoffset() is not None else None


def _records(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    try:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))
    except (OSError, UnicodeError, csv.Error):
        return []


def _eligible(
    row: dict[str, str], bank: str, service: str, received: datetime,
    mode: str, standard_sources: set[str],
) -> bool:
    if (row.get("bank") or "").strip().casefold() != bank.strip().casefold():
        return False
    if (row.get("service") or "").strip().casefold() != service.strip().casefold():
        return False
    if mode == "Standard" and not (
        (row.get("source_type") or "").strip() in standard_sources
        and (row.get("reviewed") or "").strip() == "1"
        and (row.get("source_url") or "").strip()
    ):
        return False
    if mode == "Demo" and (row.get("source_type") or "").strip() != "synthetic":
        return False
    if not (row.get("summary") or "").strip():
        return False
    published = _time(row.get("published_at"))
    valid_from = _time(row.get("valid_from"))
    valid_until = _time(row.get("valid_until"))
    return bool(
        published and valid_from and valid_until
        and valid_from < valid_until
        and published <= received
        and valid_from <= received < valid_until
    )


def _bank_conflict(text: str, bank: str, records: list[dict[str, str]]) -> bool:
    """Abstain if the text explicitly names a different known local bank."""
    known = {(row.get("bank") or "").strip() for row in records}
    mentioned = {
        name.casefold() for name in known if name
        and re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", text, re.I)
    }
    return bool(mentioned and mentioned != {bank.strip().casefold()})


def check_context(
    bank: str,
    selected_service: str,
    received_at: str | None,
    claim: dict[str, str | None],
    mode: str = "Standard",
    text: str = "",
) -> dict[str, str]:
    """Compare one explicit service claim with a notice at receipt time.

    Support concerns service availability only. It never authenticates a sender.
    """
    if mode not in NOTICE_FILES:
        return {"status": "Unclear", "detail": "Unknown analysis mode."}
    if claim["status"] != "identified" or not claim["service"] or not claim["state"]:
        return {"status": "Unclear", "detail": "No single clear service-status claim was identified in the text."}
    if selected_service.strip() and selected_service.strip().casefold() != claim["service"].casefold():
        return {"status": "Unclear", "detail": "The selected service does not match the service stated in the message."}
    received = _time(received_at)
    if not bank.strip() or received is None:
        return {"status": "Insufficient evidence", "detail": "Add the claimed bank and a timezone-aware receipt time to check dated notices."}

    records = _records(NOTICE_FILES[mode])
    if text and _bank_conflict(text, bank, records):
        return {"status": "Unclear", "detail": "The selected bank conflicts with a bank named in the message."}
    eligible = [
        row for row in records
        if (row.get("status") or "").strip() in {"paused", "operational"}
        and (row.get("notice_id") or "").strip()
        and _eligible(row, bank, claim["service"], received, mode, {"bank_official"})
    ]
    if not eligible:
        return {"status": "Insufficient evidence", "detail": "No eligible, dated notice matches the bank, service and receipt time."}
    if len({row["status"] for row in eligible}) != 1:
        return {"status": "Unclear", "detail": "Conflicting eligible notices cover this time; the claim cannot be resolved."}

    notice = max(eligible, key=lambda row: _time(row["published_at"]))
    source = "fictional demo notice" if mode == "Demo" else "reviewed bank_official notice"
    detail = (
        f"Notice {notice['notice_id']} · {source} · published {notice['published_at']} · "
        f"service: {notice['service']} · status: {notice['status']}. This does not verify the sender."
    )
    if mode == "Standard":
        detail += f" Source reference: {notice['source_url']}"
    status = "Supported" if notice["status"] == claim["state"] else "Contradicted"
    return {"status": status, "detail": detail}


def check_security_events(
    bank: str, service: str, received_at: str | None, mode: str = "Standard", text: str = ""
) -> dict[str, str]:
    """Show relevant reported context without inferring fraud from its absence."""
    if mode not in EVENT_FILES:
        return {"status": "Unclear", "detail": "Unknown analysis mode."}
    received = _time(received_at)
    if not bank.strip() or not service.strip() or received is None:
        return {"status": "Insufficient evidence", "detail": "Bank, service and receipt time are needed for a dated event lookup."}
    records = _records(EVENT_FILES[mode])
    if text and _bank_conflict(text, bank, records):
        return {"status": "Unclear", "detail": "The selected bank conflicts with a bank named in the message."}
    eligible = [
        row for row in records
        if (row.get("event_id") or "").strip()
        and _eligible(row, bank, service, received, mode, {"bank_official", "security_authority"})
    ]
    if not eligible:
        return {"status": "Insufficient evidence", "detail": "No eligible reviewed event record is available for this bank, service and time."}
    event = max(eligible, key=lambda row: _time(row["published_at"]))
    source = "fictional demo event" if mode == "Demo" else f"reviewed {event['source_type']} event"
    reference = "" if mode == "Demo" else f" Source reference: {event['source_url']}"
    return {
        "status": "Reported context",
        "detail": f"Event {event['event_id']} · {source} · published {event['published_at']} · service: {event['service']}. {event['summary']}. An event does not establish that this message is a scam.{reference}",
    }
