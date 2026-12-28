"""Freeze a reviewed run and allow one explicit Day 17 evaluation."""

import argparse
import json

from scripts.train import CSV, SPLIT, REPORT, classify, read_partition, summarize
from src.panicshield.model import FREEZE, MANIFEST, ROOT, digest, load_model


FINAL = ROOT / "reports/final_evaluation.json"


def run(command):
    if FINAL.exists():
        raise SystemExit("A final report already exists. Evaluation is locked.")
    if command == "final" and not FREEZE.is_file():
        raise SystemExit("Freeze the selected model before final evaluation.")
    pipeline, manifest = load_model()
    if (digest(CSV) != manifest["dataset_sha256"] or digest(REPORT) != manifest["validation_sha256"]
            or digest(SPLIT) != manifest["split_sha256"]):
        raise SystemExit("Dataset, split or validation report changed.")
    if command == "freeze":
        with FREEZE.open("x", encoding="utf-8") as handle:
            json.dump({"manifest": digest(MANIFEST), "version": manifest["version"]}, handle)
        print("Frozen model", manifest["version"])
        return

    # Reserve the output before reading the test partition to prevent concurrent scoring.
    with FINAL.open("x", encoding="utf-8") as handle:
        records = read_partition("test")
        flags = classify(pipeline, [row[0] for row in records])
        result = {"version": manifest["version"], "manifest": digest(MANIFEST),
                  "threshold": manifest["settings"]["threshold"], "test": summarize(records, flags)}
        json.dump(result, handle, indent=2)
    print("Saved", FINAL)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["freeze", "final"])
    args = parser.parse_args()
    try:
        run(args.command)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Cannot proceed: {error}\n")


if __name__ == "__main__":
    main()
