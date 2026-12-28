"""Recheck the local classifier with training folds and display the saved holdout score."""

import argparse
import json

from scripts.train import CSV, SPLIT, cross_validate, read_partition
from src.panicshield.model import MANIFEST, ROOT, digest, load_model


def show(label, scores):
    correct = scores["tp"] + scores["tn"]
    total = correct + scores["fp"] + scores["fn"]
    print(f"{label}: {correct:,}/{total:,} correct ({correct / total:.2%})")
    print(f"  Precision {scores['precision']:.2%} | Recall {scores['recall']:.2%} | F1 {scores['f1']:.2%}")


def check_multilingual():
    from scripts.train_multilingual import FINAL, SPLIT, build, partition
    from src.panicshield.multilingual import load_multilingual

    _, manifest = load_multilingual()
    report = json.loads(FINAL.read_text(encoding="utf-8"))
    if report["version"] != manifest["version"] or digest(SPLIT) != manifest["split_sha256"]:
        raise SystemExit("Multilingual test report or split belongs to a different run.")
    name = manifest["settings"]["name"]
    print(f"Bangla, Banglish and mixed SMS: {name} TF-IDF + logistic regression", flush=True)
    scores, _ = cross_validate(name, partition(), factory=build)
    show("Fresh cross-validation", scores["overall"])
    show("Saved final test", report["overall"])
    for language, metrics in report["by_language"].items():
        show(language, metrics)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--multilingual", action="store_true", help="Check Bangla, Banglish and mixed SMS")
    if parser.parse_args().multilingual:
        check_multilingual()
        return
    _, manifest = load_model(for_inference=True)
    if digest(CSV) != manifest["dataset_sha256"] or digest(SPLIT) != manifest["split_sha256"]:
        raise SystemExit("The local dataset or split differs from the trained run.")
    report = json.loads((ROOT / "reports/final_evaluation.json").read_text(encoding="utf-8"))
    if report["manifest"] != digest(MANIFEST) or report["version"] != manifest["version"]:
        raise SystemExit("The saved test results belong to a different model.")
    name = manifest["settings"]["name"]
    print(f"Local model: {name} TF-IDF + logistic regression", flush=True)
    scores, _ = cross_validate(name, read_partition("train"))
    for number, fold in enumerate(scores["folds"], 1):
        print(f"Fold {number}: {fold['accuracy']:.2%}")
    show("Fresh cross-validation", scores["overall"])
    show("Saved final test", report["test"]["overall"])


if __name__ == "__main__":
    main()
