"""Audit the local message dataset without printing or scoring message text.

The CSV is canonical. SQLite is opened read-only for a row-for-row cross-check.
Only aggregate structural information is written to reports/.
"""

import argparse
import csv
from collections import Counter, defaultdict
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import random
import re
import sqlite3

from src.panicshield.normalize import normalize


ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data" / "reference" / "PanicShield.csv"
SQLITE_PATH = ROOT / "data" / "reference" / "PanicShield.sqlite"
REPORT_PATH = ROOT / "reports" / "data_audit.json"
FIELDS = ("message_id", "text", "label", "split", "source_id", "source_row")
EXPECTED_LABELS = {"normal": 5424, "promo": 428, "spam": 433, "smishing": 1122}
EXPECTED_BINARY_SPLITS = {"train": 4854, "validation": 1072, "test": 1048}
LABEL_MAP = {"smishing": 1, "normal": 0, "ham": 0, "promo": 0, "spam": None, "general spam": None}
SPLITS = ("train", "validation", "test")


def _canonical(text: str) -> str:
    return " ".join(re.findall(r"\[[a-z]+\]|[a-z0-9]+", normalize(text).casefold()))


def _simhash(text: str) -> int:
    grams = {text[i : i + 4] for i in range(max(1, len(text) - 3))}
    weights = [0] * 64
    for gram in grams:
        bits = int.from_bytes(hashlib.blake2b(gram.encode(), digest_size=8).digest(), "big")
        for bit in range(64):
            weights[bit] += 1 if (bits >> bit) & 1 else -1
    return sum(1 << bit for bit, weight in enumerate(weights) if weight >= 0)


def _near_pairs(unique: list[str]):
    """Yield likely near-template pairs using deterministic, bounded criteria."""
    signatures = [_simhash(value) for value in unique]
    buckets: dict[tuple[int, int], list[int]] = defaultdict(list)
    for index, signature in enumerate(signatures):
        for band in range(8):
            buckets[(band, (signature >> (band * 8)) & 255)].append(index)

    candidates: set[tuple[int, int]] = set()
    for members in buckets.values():
        for position, left in enumerate(members):
            for right in members[position + 1 :]:
                if left != right:
                    candidates.add((left, right))

    for left, right in candidates:
        a, b = unique[left], unique[right]
        if not a or not b or min(len(a), len(b)) / max(len(a), len(b)) < 0.75:
            continue
        if (signatures[left] ^ signatures[right]).bit_count() > 7:
            continue
        if SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.90:
            yield left, right


def near_duplicate_pairs(rows: list[dict[str, str]]) -> tuple[int, int]:
    """Count cross-split, high-similarity pairs; no text leaves this function.

    Candidate search uses eight SimHash bands. A candidate is counted only if
    Hamming distance <= 7, length ratio >= .75 and SequenceMatcher >= .90.
    This is a heuristic, not proof that all near duplicates were found.
    """
    by_text: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        if row["split"] in SPLITS:
            by_text[_canonical(row["text"])][row["split"]] += 1
    unique = list(by_text)
    distinct = 0
    weighted = 0
    for left, right in _near_pairs(unique):
        a, b = unique[left], unique[right]
        cross_pairs = sum(
            count_a * count_b
            for split_a, count_a in by_text[a].items()
            for split_b, count_b in by_text[b].items()
            if split_a != split_b
        )
        if cross_pairs:
            distinct += 1
            weighted += cross_pairs
    return distinct, weighted


def _cross_split_pairs(rows: list[dict[str, str]], key) -> int:
    groups: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        if row["split"] in SPLITS:
            groups[key(row["text"])][row["split"]] += 1
    return sum(
        counts["train"] * counts["validation"]
        + counts["train"] * counts["test"]
        + counts["validation"] * counts["test"]
        for counts in groups.values()
    )


def read_csv(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = reader.fieldnames or []
        required = set(FIELDS) - {"split"}
        if missing := required - set(columns):
            raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
        rows = list(reader)
    if not rows:
        raise ValueError("The CSV has no rows")
    unknown = sorted({row["label"].strip().lower() for row in rows} - LABEL_MAP.keys())
    if unknown:
        raise ValueError(f"Unmapped labels: {', '.join(unknown)}. Ask the dataset owner before proceeding.")
    return rows, columns


def split_if_missing(
    rows: list[dict[str, str]], columns: list[str], source: Path, output_dir: Path | None = None
) -> tuple[list[dict[str, str]], Path | None]:
    """Create a new, grouped split only when the source has no split column.

    Exact normalized duplicate text is removed. Canonical templates remain in
    one group; greedy assignment approximates 70/15/15 by label and total size.
    """
    if "split" in columns and any(row.get("split", "").strip() for row in rows):
        return rows, None

    unique: dict[str, dict[str, str]] = {}
    for row in rows:
        key = row["text"].strip()
        if key in unique:
            previous = unique[key]
            if LABEL_MAP[previous["label"].strip().lower()] != LABEL_MAP[row["label"].strip().lower()]:
                raise ValueError("Duplicate text has conflicting labels; review it before splitting.")
            continue
        unique[key] = row
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in unique.values():
        groups[_canonical(row["text"])].append(row)

    # Join very similar canonical templates before assigning any split.
    templates = list(groups)
    parent = list(range(len(templates)))

    def root(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for left, right in _near_pairs(templates):
        parent[root(right)] = root(left)
    merged: dict[int, list[dict[str, str]]] = defaultdict(list)
    for index, template in enumerate(templates):
        merged[root(index)].extend(groups[template])

    rng = random.Random(42)
    group_list = list(merged.values())
    rng.shuffle(group_list)
    group_list.sort(key=len, reverse=True)
    ratios = {"train": 0.70, "validation": 0.15, "test": 0.15}
    totals = Counter(LABEL_MAP[row["label"].strip().lower()] for row in unique.values())
    assigned: dict[str, Counter[int | None]] = {split: Counter() for split in SPLITS}
    output: list[dict[str, str]] = []
    for group in group_list:
        composition = Counter(LABEL_MAP[row["label"].strip().lower()] for row in group)

        def deficit(split: str) -> float:
            return sum(
                size * (totals[label] * ratios[split] - assigned[split][label]) / max(1, totals[label])
                for label, size in composition.items()
            )

        choice = max(SPLITS, key=deficit)
        assigned[choice].update(composition)
        output.extend({**row, "split": choice} for row in group)

    destination = (output_dir or ROOT / "data" / "processed") / f"{source.stem}_split.csv"
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[field for field in columns if field != "split"] + ["split"])
        writer.writeheader()
        writer.writerows(output)
    return output, destination


def sqlite_cross_check(path: Path, rows: list[dict[str, str]]) -> dict[str, object]:
    if not path.exists():
        return {"status": "missing", "note": "SQLite cross-check unavailable"}
    connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        fields = [field for field in FIELDS if field in rows[0]]
        query = "SELECT " + ", ".join(fields) + " FROM messages"
        db_rows = Counter(tuple(str(value) if value is not None else "" for value in record) for record in connection.execute(query))
        csv_rows = Counter(tuple(row.get(field, "") for field in fields) for row in rows)
        missing = sum((csv_rows - db_rows).values())
        extra = sum((db_rows - csv_rows).values())
        return {"status": "match" if not missing and not extra else "different", "csv_only_rows": missing, "sqlite_only_rows": extra}
    finally:
        connection.close()


def audit(rows: list[dict[str, str]], columns: list[str], csv_path: Path, sqlite_path: Path, generated_split: Path | None) -> dict[str, object]:
    labels = Counter(row["label"].strip().lower() for row in rows)
    splits = Counter(row.get("split", "").strip() or "(missing)" for row in rows)
    binary = [row for row in rows if LABEL_MAP[row["label"].strip().lower()] is not None]
    binary_splits = Counter(row.get("split", "").strip() or "(missing)" for row in binary)
    ids = Counter(row["message_id"] for row in rows)
    near_distinct, near_weighted = near_duplicate_pairs(rows)
    warnings = []
    if csv_path.name.casefold() == "panicshield.csv":
        if len(rows) != 7407:
            warnings.append(f"Row count differs from reference: expected 7407, found {len(rows)}")
        if dict(labels) != EXPECTED_LABELS:
            warnings.append("Label counts differ from the expected PanicShield reference")
        if dict(binary_splits) != EXPECTED_BINARY_SPLITS:
            warnings.append("Binary split counts differ from the expected reference")
    if any(row.get("split", "") not in SPLITS for row in binary):
        warnings.append("A binary-task row has an invalid or missing split")
    cross_check = sqlite_cross_check(sqlite_path, rows) if generated_split is None else {"status": "not_applicable", "note": "A new split was generated from a CSV without one"}
    if cross_check["status"] == "different":
        warnings.append("SQLite messages differ from the canonical CSV")
    cautions = []
    if near_weighted:
        cautions.append("Likely near-duplicate text crosses the supplied splits. Existing split was preserved; review leakage risk before model selection.")
    try:
        display_csv = str(csv_path.relative_to(ROOT))
    except ValueError:
        display_csv = str(csv_path)
    return {
        "source": {"format": "CSV (UTF-8 with optional BOM)", "canonical": display_csv, "sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(), "sqlite_cross_check": cross_check},
        "columns": columns,
        "row_count": len(rows),
        "label_counts": dict(sorted(labels.items())),
        "split_counts_all": dict(sorted(splits.items())),
        "binary_task": {"positive": "smishing", "negative": ["normal", "ham", "promo"], "excluded": ["spam", "general spam"], "row_count": len(binary), "split_counts": dict(sorted(binary_splits.items()))},
        "source_counts": dict(sorted(Counter(row["source_id"] for row in rows).items())),
        "missing_fields": {field: sum(not row.get(field, "").strip() for row in rows) for field in columns},
        "duplicate_ids": {"extra_rows": sum(count - 1 for count in ids.values() if count > 1), "id_groups": sum(count > 1 for count in ids.values())},
        "cross_split_overlap": {
            "exact_text_pairs": _cross_split_pairs(rows, lambda value: value),
            "normalized_template_pairs": _cross_split_pairs(rows, _canonical),
            "near_duplicate_distinct_template_pairs": near_distinct,
            "near_duplicate_message_pairs": near_weighted,
            "method": "Canonical text uses shared normalization and punctuation folding. Near pairs are heuristic SimHash candidates (Hamming <= 7, length ratio >= .75) confirmed by SequenceMatcher >= .90; identical canonical templates are counted separately.",
        },
        "split_origin": "generated (seed 42, canonical-template groups)" if generated_split else "provided by CSV",
        "generated_split": str(generated_split) if generated_split else None,
        "warnings": warnings,
        "cautions": cautions,
        "test_partition_policy": "Only aggregate structure and overlap counts; no test messages or model scores are reported.",
    }


def write_reports(report: dict[str, object], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    excluded_count = report["row_count"] - report["binary_task"]["row_count"]
    lines = [
        "# PanicShield data audit", "",
        "Aggregate structural checks only. No test message text or test model metrics are shown.", "",
        f"Split origin: {report['split_origin']}. The all-row split totals include {excluded_count} rows excluded from the binary task.", "",
    ]
    for title, key in (("Source", "source"), ("Labels", "label_counts"), ("Splits (all rows)", "split_counts_all"), ("Binary task", "binary_task"), ("Sources", "source_counts"), ("Missing fields", "missing_fields"), ("Duplicate IDs", "duplicate_ids"), ("Cross-split overlap", "cross_split_overlap")):
        lines.extend([f"## {title}", "", "```json", json.dumps(report[key], indent=2, ensure_ascii=False), "```", ""])
    lines.extend(["## Columns", "", ", ".join(f"`{name}`" for name in report["columns"]), "", "## Warnings", ""])
    lines.extend([f"- {warning}" for warning in report["warnings"]] or ["- None for the expected reference counts and mapping."])
    lines.extend(["", "## Cautions", ""])
    lines.extend([f"- {caution}" for caution in report["cautions"]] or ["- None detected by these structural checks."])
    lines.extend(["", "## Limits", "", "Near-duplicate detection is a heuristic and may miss some paraphrases. Overlap counts describe data structure, not model performance.", ""])
    output.with_suffix(".md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=CSV_PATH)
    parser.add_argument("--sqlite", type=Path, default=SQLITE_PATH)
    parser.add_argument("--report", type=Path, default=REPORT_PATH)
    args = parser.parse_args()
    rows, columns = read_csv(args.csv)
    rows, generated_split = split_if_missing(rows, columns, args.csv)
    if generated_split:
        columns = [field for field in columns if field != "split"] + ["split"]
    report = audit(rows, columns, args.csv, args.sqlite, generated_split)
    write_reports(report, args.report)
    print(f"Audit complete: {report['row_count']} rows; report saved to {args.report}")
    print(f"SQLite cross-check: {report['source']['sqlite_cross_check']['status']}")
    print(f"Warnings: {len(report['warnings'])}")


if __name__ == "__main__":
    main()
