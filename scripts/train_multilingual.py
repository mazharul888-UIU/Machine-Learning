"""Run the Bangla, Banglish and mixed SMS experiment in a separate local directory."""

import argparse
from collections import Counter, defaultdict
import csv
import json
import random
import re
from uuid import uuid4

import joblib
from sklearn.model_selection import StratifiedGroupKFold

from scripts.audit_data import _near_pairs
from scripts.collect_multilingual import LANGUAGES, OUTPUT
from scripts.train import FOLDS, classify, cross_validate, make_pipeline, summarize
from src.panicshield.model import LABELS, ROOT, SEED, SETTINGS, THRESHOLD, digest
from src.panicshield.multilingual import (
    ARTIFACT, DIRECTORY, FROZEN, MANIFEST, clean, load_multilingual, settings,
)


SPLIT = DIRECTORY / "split.json"
VALIDATION = ROOT / "reports/multilingual_validation.json"
FINAL = ROOT / "reports/multilingual_test.json"
FILES = {language: OUTPUT / (name + ".csv") for language, name in LANGUAGES.items()}


def sources():
    summary = json.loads((OUTPUT / "summary.json").read_text(encoding="utf-8"))
    hashes = {path.name: digest(path) for path in FILES.values()}
    if any(summary["files"][name]["sha256"] != value for name, value in hashes.items()):
        raise ValueError("Source CSV differs from the collected copy.")
    return hashes


def rows():
    for language, path in FILES.items():
        with path.open(encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["language"] != language or row["label"] not in {"normal", "promo", "smishing"}:
                    raise ValueError("Unexpected source label or language.")
                yield row


def template_groups(messages):
    """Keep Bengali vowel marks and join near matches across all three languages."""
    templates = {}
    indices = []
    for row in messages:
        key = re.sub(r"[^\w\u0980-\u09ff]+", " ", clean(row["text"]).casefold()).strip()
        indices.append(templates.setdefault(key, len(templates)))
    parents = list(range(len(templates)))

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    for left, right in _near_pairs(list(templates)):
        parents[root(right)] = root(left)
    return [root(i) for i in indices]


def assign(messages, groups):
    strata = [(row["language"], LABELS[row["label"]]) for row in messages]
    members = defaultdict(list)
    for i, group in enumerate(groups):
        members[group].append(i)
    held = {group for row, group in zip(messages, groups, strict=True) if row["split"] == "test"}
    totals = Counter(strata)
    remaining = Counter()
    for language in LANGUAGES:
        total = totals[language, 0] + totals[language, 1]
        remaining[language, 1] = round(totals[language, 1] * 0.30)
        remaining[language, 0] = round(total * 0.30) - remaining[language, 1]
    for group in held:
        remaining.subtract(strata[i] for i in members[group])
    candidates = sorted(set(members) - held)
    random.Random(SEED).shuffle(candidates)
    for group in candidates:
        counts = Counter(strata[i] for i in members[group])
        if all(remaining[key] >= n for key, n in counts.items()):
            remaining.subtract(counts)
            held.add(group)
    if any(remaining.values()):
        raise ValueError(f"Cannot meet the 30% targets with intact templates: {remaining}")

    train = [i for i, g in enumerate(groups) if g not in held]
    assignments = {row["message_id"]: "test" for row in messages}
    cv = StratifiedGroupKFold(n_splits=FOLDS, shuffle=True, random_state=SEED)
    classes = [f"{strata[i][0]}-{strata[i][1]}" for i in train]
    for fold, (_, valid) in enumerate(cv.split(train, classes, [groups[i] for i in train])):
        for position in valid:
            assignments[messages[train[position]]["message_id"]] = fold
    for indices in members.values():
        if len({assignments[messages[i]["message_id"]] for i in indices}) != 1:
            raise ValueError("A template crosses a partition.")
    return assignments


def save(path, data):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)


def split_data():
    if SPLIT.exists():
        raise SystemExit("Multilingual split already exists.")
    hashes = sources()
    messages = list(rows())
    if len(messages) != 5270 or len({r["message_id"] for r in messages}) != 5270:
        raise ValueError("Unexpected row count or repeated IDs.")
    groups = template_groups(messages)
    assignments = assign(messages, groups)
    if Counter(assignments.values())["test"] != 1581:
        raise ValueError("Unexpected holdout size.")
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    save(SPLIT, {"hashes": hashes, "seed": SEED, "groups": len(set(groups)),
                 "assignments": assignments})
    print("Groups", len(set(groups)), "Partitions", Counter(assignments.values()))


def partition(test=False):
    split = json.loads(SPLIT.read_text(encoding="utf-8"))
    if sources() != split["hashes"]:
        raise ValueError("Source changed since splitting.")
    records = []
    for row in rows():
        fold = split["assignments"][row["message_id"]]
        if (fold == "test") == test:
            records.append((clean(row["text"]), LABELS[row["label"]], row["language"], fold))
    if len(records) != (1581 if test else 3689):
        raise ValueError("Incorrect partition size.")
    return records


def build(name):
    return make_pipeline(name, settings=settings(name))


def train():
    if any(path.exists() for path in (MANIFEST, ARTIFACT, FROZEN, VALIDATION, FINAL)):
        raise SystemExit("Existing multilingual run found.")
    records = partition()
    results = {}
    for name in SETTINGS:
        results[name], _ = cross_validate(name, records, factory=build)
        print(name, "mean fold F1", results[name]["mean_f1"], flush=True)
    selected = max(SETTINGS, key=lambda name: (results[name]["mean_f1"],
                   -results[name]["overall"]["fp"], name == "word"))
    pipeline = build(selected).fit([r[0] for r in records], [r[1] for r in records])
    version = uuid4().hex
    with ARTIFACT.open("xb") as handle:
        joblib.dump(pipeline, handle)
    save(VALIDATION, {"version": version, "selected": selected, "folds": FOLDS,
                      "train": len(records), "results": results})
    save(MANIFEST, {"version": version, "settings": settings(selected),
                    "artifact_sha256": digest(ARTIFACT), "split_sha256": digest(SPLIT),
                    "validation_sha256": digest(VALIDATION), "sources": sources()})
    save(FROZEN, {"version": version, "manifest": digest(MANIFEST)})
    print("Frozen", selected, results[selected]["overall"])


def evaluate():
    if FINAL.exists():
        raise SystemExit("Multilingual holdout already evaluated.")
    pipeline, manifest = load_multilingual()
    if (manifest["settings"] != settings(manifest["settings"]["name"])
            or manifest["split_sha256"] != digest(SPLIT)
            or manifest["validation_sha256"] != digest(VALIDATION)
            or manifest["sources"] != sources()):
        raise ValueError("Frozen experiment changed.")
    with FINAL.open("x", encoding="utf-8") as handle:
        records = partition(test=True)
        flags = classify(pipeline, [r[0] for r in records])
        scores = summarize(records, flags)
        scores["by_language"] = scores.pop("by_source")
        result = {"version": manifest["version"], "model": manifest["settings"]["name"],
                  "threshold": THRESHOLD, "test": len(records), **scores}
        json.dump(result, handle, indent=2)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    commands = {"split": split_data, "train": train, "test": evaluate}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=commands)
    commands[parser.parse_args().stage]()
