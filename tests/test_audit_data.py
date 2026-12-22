"""Audit helpers are checked with fictional rows, never test-set messages."""

from pathlib import Path

import pytest

from scripts.audit_data import LABEL_MAP, read_csv, split_if_missing


def test_label_mapping_is_explicit() -> None:
    assert LABEL_MAP["smishing"] == 1
    assert LABEL_MAP["normal"] == LABEL_MAP["ham"] == LABEL_MAP["promo"] == 0
    assert LABEL_MAP["spam"] is None


def test_unknown_label_stops_before_split(tmp_path: Path) -> None:
    source = tmp_path / "messages.csv"
    source.write_text(
        "message_id,text,label,source_id,source_row\n1,Example text,unclear,fixture,1\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Unmapped labels"):
        read_csv(source)


def test_missing_split_groups_templates_and_saves_new_file(tmp_path: Path) -> None:
    source = tmp_path / "fictional.csv"
    columns = ["message_id", "text", "label", "source_id", "source_row"]
    rows = [
        {"message_id": str(i), "text": f"Example {chr(65 + i) * 20} alert 1000", "label": "smishing" if i % 2 else "normal", "source_id": "fixture", "source_row": str(i)}
        for i in range(20)
    ]
    # Two messages have the same template after the long numbers are masked.
    rows[-1]["text"] = "Another example alert 9999"
    rows[-2]["text"] = "Another example alert 8888"
    rows.append({**rows[0], "message_id": "duplicate"})
    output, path = split_if_missing(rows, columns, source, tmp_path)
    assert path is not None and path.exists()
    assert len(output) == 20
    grouped = {row["split"] for row in output if row["text"].startswith("Another example alert")}
    assert len(grouped) == 1
    assert set(row["split"] for row in output) == {"train", "validation", "test"}
    with pytest.raises(FileExistsError):
        split_if_missing(rows, columns, source, tmp_path)

    blank_column_rows = [{**row, "split": ""} for row in rows]
    output_with_blank, _ = split_if_missing(
        blank_column_rows, columns + ["split"], tmp_path / "blank.csv", tmp_path
    )
    assert all(row["split"] in {"train", "validation", "test"} for row in output_with_blank)
