"""Collect the non-English SI subsets locally. Run separately from the offline app."""

from collections import Counter
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import pyarrow.parquet as parquet
import requests


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data/private/multilingual"
SOURCE = "https://huggingface.co/datasets/shariul-islam/bengali-sms-smishing-dataset"
REVISION = "9d7c131cc63187c54dfd069d8070776c82f0be45"
SIZES = {"train": 4903, "validation": 701, "test": 1401}
LANGUAGES = {"Bengali": "bangla", "Banglish": "banglish", "CodeMix": "mixed"}
LABELS = {"smish": "smishing", "normal": "normal", "promo": "promo"}
FIELDS = ["message_id", "text", "label", "split", "source_id", "source_row", "language"]


def collect():
    records = {language: [] for language in LANGUAGES}
    checksums = {}
    counts = Counter()
    for split, size in SIZES.items():
        url = f"{SOURCE}/resolve/{REVISION}/data/{split}-00000-of-00001.parquet"
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        checksums[split] = sha256(response.content).hexdigest()
        rows = parquet.read_table(BytesIO(response.content)).to_pylist()
        if len(rows) != size:
            raise ValueError(f"Unexpected {split} size.")
        for index, row in enumerate(rows, 1):
            language = row["source"]
            label = LABELS[row["label"]]
            counts[language] += 1
            if language == "English":
                continue
            if not row["text"].strip():
                raise ValueError("Empty SMS in source.")
            records[language].append({
                "message_id": f"SI-{split}-{index}", "text": row["text"],
                "label": label, "split": split, "source_id": "SI",
                "source_row": f"{split}:{index}", "language": language,
            })
    if set(counts) != set(LANGUAGES) | {"English"}:
        raise ValueError("Unexpected language coverage.")
    return records, checksums, counts


def main():
    if OUTPUT.exists():
        raise SystemExit("Local collection already exists.")
    records, checksums, counts = collect()
    OUTPUT.mkdir(parents=True, exist_ok=False)
    summary = {"source": SOURCE, "revision": REVISION, "source_sha256": checksums,
               "source_counts": dict(counts), "files": {}}
    for language, rows in records.items():
        path = OUTPUT / (LANGUAGES[language] + ".csv")
        with path.open("x", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        summary["files"][path.name] = {
            "rows": len(rows), "labels": dict(Counter(row["label"] for row in rows)),
            "splits": dict(Counter(row["split"] for row in rows)),
            "sha256": sha256(path.read_bytes()).hexdigest(),
        }
        print(path.name, summary["files"][path.name]["labels"])
    with (OUTPUT / "summary.json").open("x", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)


if __name__ == "__main__":
    main()
