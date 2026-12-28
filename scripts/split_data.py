"""Build the 70/30 experiment without changing the supplied CSV."""

from collections import Counter, defaultdict
import json
import random

from sklearn.model_selection import StratifiedGroupKFold

from scripts.audit_data import _canonical, _near_pairs, read_csv
from src.panicshield.model import LABELS, MODELS, ROOT, SEED, digest


CSV = ROOT / "data/reference/PanicShield.csv"
SPLIT = MODELS / "split.json"
FOLDS = 5


def template_groups(rows):
    templates = {}
    indices = [templates.setdefault(_canonical(row["text"]), len(templates)) for row in rows]
    parents = list(range(len(templates)))

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    for a, b in _near_pairs(list(templates)):
        parents[root(b)] = root(a)
    return [root(i) for i in indices]


def assign(rows, groups):
    labels = [LABELS[row["label"].strip().lower()] for row in rows]
    members = defaultdict(list)
    for i, group in enumerate(groups):
        members[group].append(i)
    # Preserve all original test records and their template neighbours.
    held = {group for group, row in zip(groups, rows, strict=True) if row["split"] == "test"}
    positives = round(sum(labels) * 0.30)
    target = {1: positives, 0: round(len(labels) * 0.30) - positives}
    remaining = Counter(target)
    for group in held:
        remaining.subtract(labels[i] for i in members[group])
    choices = sorted(set(members) - held)
    random.Random(SEED).shuffle(choices)
    for group in choices:
        counts = Counter(labels[i] for i in members[group])
        if all(counts[k] <= remaining[k] for k in counts):
            held.add(group)
            remaining.subtract(counts)
    if any(remaining.values()):
        raise ValueError("Cannot reach the requested class counts with intact groups.")

    train = [i for i, group in enumerate(groups) if group not in held]
    assignments = {row["message_id"]: "test" for row in rows}
    cv = StratifiedGroupKFold(n_splits=FOLDS, shuffle=True, random_state=SEED)
    for fold, (_, validation) in enumerate(cv.split(train, [labels[i] for i in train],
                                                      [groups[i] for i in train])):
        for position in validation:
            assignments[rows[train[position]]["message_id"]] = fold
    partitions = defaultdict(set)
    for row, group in zip(rows, groups, strict=True):
        partitions[group].add(assignments[row["message_id"]])
    if any(len(values) != 1 for values in partitions.values()):
        raise ValueError("Template group crosses a partition.")
    return assignments


def main():
    if SPLIT.exists():
        raise SystemExit("Split already exists.")
    source_hash = digest(CSV)
    rows, _ = read_csv(CSV)
    rows = [row for row in rows if LABELS[row["label"].strip().lower()] is not None]
    if len(rows) != 6974 or len({r["message_id"] for r in rows}) != len(rows):
        raise ValueError("Unexpected binary dataset or duplicate IDs.")
    groups = template_groups(rows)
    assignments = assign(rows, groups)
    if digest(CSV) != source_hash:
        raise ValueError("Dataset changed during splitting.")
    MODELS.mkdir(exist_ok=True)
    with SPLIT.open("x", encoding="utf-8") as handle:
        json.dump({"dataset_sha256": source_hash, "seed": SEED, "folds": FOLDS,
                   "groups": len(set(groups)), "assignments": assignments}, handle)
    print("Partition sizes", Counter(assignments.values()))
    print("Template groups", len(set(groups)))


if __name__ == "__main__":
    main()
