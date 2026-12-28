"""Fictional cases only. This suite never fits a classifier or reads reference SMS."""

import csv

import pytest

from src.panicshield import model
from src.panicshield.analyze import analyze
from src.panicshield.claims import extract_claim
from src.panicshield.rules import detect_secret_request, has_payout_offer, sim_warning


@pytest.mark.parametrize("text, expected", [
    ("Your SIM will be blocked. Verify at https://example.test", True),
    ("সিম চালু রাখতে ওটিপি পাঠান", True),
    ("SIM registration er jonno NID din", True),
    ("Your SIM is active. Never share your OTP.", False),
    ("সিমের ওটিপি কাউকে দেবেন না।", False),
    ("Your data package has 2 GB remaining.", False),
    ("SIM registration complete.", False),
])
def test_sim_request(text, expected):
    assert bool(sim_warning(text, operator_selected=True)) == expected


@pytest.mark.parametrize("text, expected", [
    ("klke paben 10 lakh", True),
    ("Apni 5 lac taka jitechen", True),
    ("আগামীকাল ১০ লক্ষ টাকা পাবেন", True),
    ("You won 1 crore!", True),
    ("10 lakh", False),
    ("Your loan limit is 10 lakh", False),
    ("You will receive a 10 lakh salary payment", False),
    ("১০ লাখ টাকা পাবেন না", False),
    ("10 lakh taka deposit. You can claim a receipt.", False),
])
def test_payout_offer(text, expected):
    assert has_payout_offer(text) is expected


@pytest.mark.parametrize("message, expected", [
    ("Never share your OTP. Verify your account in the app.", "warning"),
    ("Do not disclose your PIN, but send your OTP.", "request"),
    ("We will never ask you to share your password.", "warning"),
    ("We need your verification code.", "request"),
    ("Your OTP has expired.", "none"),
])
def test_action(message, expected):
    assert detect_secret_request(message)["kind"] == expected


@pytest.mark.parametrize("message, state", [
    ("App login is not available.", "paused"),
    ("Online banking is no longer unavailable.", "operational"),
    ("Card payments are not operational.", "paused"),
    ("App login is available. App login is paused.", None),
    ("Mobile transfers and app login are down.", None),
])
def test_claim(message, state):
    assert extract_claim(message)["state"] == state


def test_demo_cases(monkeypatch, tmp_path):
    monkeypatch.setattr(model, "MANIFEST", tmp_path / "absent.json")
    cues = {"Secret disclosure requested": "requests_secret",
            "Safety warning found": "warns_against_sharing",
            "No secret-request cue identified": "none"}
    with (model.ROOT / "data/examples/demo_cases.csv").open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            result = analyze(row["text"], row["bank"], row["service"], row["received_at"], "Demo")
            claim = result["notice"].lower()
            if claim == "insufficient evidence":
                claim = "unclear"
            assert claim == row["expected_claim"], row["case_id"]
            assert cues[result["action"]] == row["expected_cue"], row["case_id"]
            if row["expected_cue"] == "requests_secret":
                assert result["recommendation_level"] == "warning"
