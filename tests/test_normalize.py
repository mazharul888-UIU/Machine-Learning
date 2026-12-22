"""Normalization uses fictional input only."""

import pytest

from src.panicshield.normalize import normalize


def test_masks_contacts_and_secret_values() -> None:
    text = "OTP: 123456, email help@example.test, call +880 1712 345678; visit https://example.test/check."
    assert normalize(text) == (
        "OTP: [NUMBER], email [EMAIL], call [NUMBER]; visit [URL]."
    )


def test_keeps_markers_negation_and_spacing() -> None:
    assert normalize("  Never  share [URL]\nDo not reveal [NUMBER] or [email]. ") == (
        "Never share [URL] Do not reveal [NUMBER] or [EMAIL]."
    )


def test_masks_pin_and_password_values_without_erasing_cues() -> None:
    assert normalize("PIN 123; password=hunter2") == "PIN [NUMBER]; password=[NUMBER]"
    assert normalize("Never share your PIN or password.") == "Never share your PIN or password."
    assert normalize("PIN: never share it. Password: do not disclose it.") == (
        "PIN: never share it. Password: do not disclose it."
    )


def test_masks_bare_domains_and_long_numbers() -> None:
    assert normalize("Go to example.test/help; code is 9876543210") == (
        "Go to [URL]; code is [NUMBER]"
    )
    assert normalize("Call (555) 123-4567 now.") == "Call [NUMBER] now."


def test_rejects_non_text() -> None:
    with pytest.raises(TypeError):
        normalize(None)  # type: ignore[arg-type]
