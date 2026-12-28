"""Select a classifier by grouped cross-validation within the 70% training set."""

from collections import Counter
import csv
import json
import re
from uuid import uuid4

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from sklearn.pipeline import Pipeline

from src.panicshield.model import (
    ARTIFACT, FREEZE, LABELS, MANIFEST, MODELS, ROOT, SETTINGS, THRESHOLD, config, digest,
)
from src.panicshield.normalize import normalize
from src.panicshield.rules import detect_secret_request
from scripts.split_data import CSV, SPLIT, FOLDS


EXPECTED = {"train": 4882, "test": 2092}
MASK = re.compile(r"\[(?:NUMBER|URL|EMAIL)\]")
REPORT = ROOT / "reports/validation.json"


def read_partition(partition):
    """Only normalize the requested partition. The split contains IDs and folds only."""
    split = json.loads(SPLIT.read_text(encoding="utf-8"))
    if split["dataset_sha256"] != digest(CSV) or split["folds"] != FOLDS:
        raise ValueError("Split does not match this dataset or fold count.")
    assignments = split["assignments"]
    records = []
    with CSV.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            fold = assignments.get(row["message_id"])
            if fold is None or (fold == "test") != (partition == "test"):
                continue
            target = LABELS[row["label"].strip().lower()]
            if target is None or not row["text"].strip():
                raise ValueError("Invalid training or evaluation row.")
            records.append((normalize(row["text"]), target, row["source_id"], fold))
    if len(records) != EXPECTED[partition]:
        raise ValueError(f"Unexpected {partition} count")
    return records


def make_pipeline(name, *, settings=None):
    settings = settings or config(name)
    tfidf = settings["tfidf"]
    tfidf["ngram_range"] = tuple(tfidf["ngram_range"])
    return Pipeline([
        ("tfidf", TfidfVectorizer(**tfidf)),
        ("classifier", LogisticRegression(**settings["classifier"])),
    ])


def metrics(targets, flags):
    tn, fp, fn, tp = confusion_matrix(targets, flags, labels=[0, 1]).ravel()
    precision, recall, f1, _ = precision_recall_fscore_support(
        targets, flags, average="binary", zero_division=0
    )
    return {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
            "accuracy": float((tp + tn) / len(targets)),
            "precision": float(precision), "recall": float(recall), "f1": float(f1)}


def summarize(validation, flags):
    targets = [row[1] for row in validation]
    sources = sorted({row[2] for row in validation})
    by_source = {}
    for source in sources:
        indices = [i for i, row in enumerate(validation) if row[2] == source]
        by_source[source] = metrics([targets[i] for i in indices], [flags[i] for i in indices])
    return {"overall": metrics(targets, flags), "by_source": by_source}


def classify(pipeline, texts):
    return (pipeline.predict_proba(texts)[:, 1] >= THRESHOLD).tolist()


def error_summary(validation, flags):
    """Count error patterns without writing message text or identifiers."""
    counts = Counter()
    for (text, target, source, _), flag in zip(validation, flags, strict=True):
        if flag != target:
            kind = "false_positive" if flag else "false_negative"
            marker = "masked" if MASK.search(text) else "no_marker"
            cue = detect_secret_request(text)["kind"]
            counts[f"{kind}/{source}/{marker}/{cue}"] += 1
    return dict(counts)


def cross_validate(name, records, remove_masks=False, *, factory=make_pipeline):
    texts = [MASK.sub(" ", row[0]) if remove_masks else row[0] for row in records]
    predictions = [None] * len(records)
    folds = []
    for fold in range(FOLDS):
        fit = [i for i, row in enumerate(records) if row[3] != fold]
        valid = [i for i, row in enumerate(records) if row[3] == fold]
        pipeline = factory(name)
        pipeline.fit([texts[i] for i in fit], [records[i][1] for i in fit])
        flags = classify(pipeline, [texts[i] for i in valid])
        for i, flag in zip(valid, flags, strict=True):
            predictions[i] = flag
        folds.append(metrics([records[i][1] for i in valid], flags))
    if None in predictions:
        raise ValueError("Missing out-of-fold predictions.")
    scores = summarize(records, predictions)
    scores["folds"] = folds
    scores["mean_f1"] = sum(fold["f1"] for fold in folds) / FOLDS
    return scores, predictions


def main():
    if FREEZE.exists():
        raise SystemExit("Frozen run. Training is locked.")
    if ARTIFACT.exists() or MANIFEST.exists() or REPORT.exists():
        raise SystemExit("Existing run found. Archive its files before a new run.")
    data_hash = digest(CSV)
    split_hash = digest(SPLIT)
    validation = read_partition("train")
    val_text = [row[0] for row in validation]
    results = {
        "constant_negative": summarize(validation, [False] * len(validation)),
        "masked_token": summarize(validation, [bool(MASK.search(t)) for t in val_text]),
    }
    flags = {}
    for name in SETTINGS:
        results[name], flags[name] = cross_validate(name, validation)
        print(name, "mean CV F1", results[name]["mean_f1"], flush=True)

    def rank(name):
        scores = results[name]["overall"]
        return results[name]["mean_f1"], -scores["fp"], name == "word"

    selected = max(SETTINGS, key=rank)
    original = flags[selected]
    with_rules = [flag or detect_secret_request(text)["warning"]
                  for flag, text in zip(original, val_text, strict=True)]
    without_masks, _ = cross_validate(selected, validation, remove_masks=True)
    pipeline = make_pipeline(selected).fit(val_text, [row[1] for row in validation])
    report = {
        "version": uuid4().hex, "threshold": THRESHOLD, "selected": selected,
        "protocol": "70/30 grouped holdout, 5-fold grouped CV on training only",
        "partitions": EXPECTED, "validation": results, "without_masks": without_masks,
        "text_plus_rules": summarize(validation, with_rules),
        "error_patterns": error_summary(validation, original),
    }
    if digest(CSV) != data_hash or digest(SPLIT) != split_hash:
        raise SystemExit("Dataset or split changed during training")
    MODELS.mkdir(exist_ok=True)
    REPORT.parent.mkdir(exist_ok=True)
    with ARTIFACT.open("xb") as handle:
        joblib.dump(pipeline, handle)
    with REPORT.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    manifest = {
        "version": report["version"], "settings": config(selected),
        "dataset_sha256": data_hash, "split_sha256": split_hash, "artifact_sha256": digest(ARTIFACT),
        "validation_sha256": digest(REPORT),
    }
    with MANIFEST.open("x", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
    print(selected, results[selected]["overall"])


if __name__ == "__main__":
    main()
