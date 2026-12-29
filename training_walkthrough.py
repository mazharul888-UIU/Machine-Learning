"""PanicShield training walkthrough. Run from the project root.

    python training_walkthrough.py english
    python training_walkthrough.py multilingual

This exercise uses the saved 70/30 splits and fits a pipeline in memory.
It reads only training records into the pipeline and writes no artifacts.
"""

import argparse
from collections import Counter

from scripts.train import cross_validate, make_pipeline, read_partition
from src.panicshield.model import LABELS, SETTINGS


def train_for_study(language):
    # 1. Reuse the project's grouped split. Each training record contains
    # (cleaned SMS, binary label, source or language, validation fold).
    # The split builders are scripts/split_data.py and scripts/train_multilingual.py.
    if language == "english":
        # read_partition uses normalize() to mask links, emails and numbers.
        records = read_partition("train")
        build_pipeline = make_pipeline
    else:
        from scripts.train_multilingual import build, partition

        # The multilingual cleaner applies Unicode NFC before normalize().
        records = partition(test=False)
        build_pipeline = build

    # 2. Separate the input (X) from the answer (y).
    # LABELS maps smishing to 1, normal/ham/promo to 0 and excludes general spam.
    X_train = [record[0] for record in records]
    y_train = [record[1] for record in records]
    print("Label mapping:", LABELS)
    print("Training rows:", len(X_train))
    print("Class counts:", dict(Counter(y_train)))
    print("Fold sizes:", dict(Counter(record[3] for record in records)))

    # 3. Compare word and character TF-IDF with logistic regression.
    # Each of the five folds fits a fresh vectorizer on the other four folds.
    scores = {}
    for name in SETTINGS:
        scores[name], _ = cross_validate(name, records, factory=build_pipeline)
        print(name, "mean validation F1:", round(scores[name]["mean_f1"], 4))

    # 4. Select the highest mean F1. Break ties by fewer false positives,
    # then prefer word features, as in the original training scripts.
    def rank(name):
        result = scores[name]
        return result["mean_f1"], -result["overall"]["fp"], name == "word"

    selected = max(SETTINGS, key=rank)
    print("Selected features:", selected)

    # 5. Fit TF-IDF and logistic regression on all training rows together.
    model = build_pipeline(selected)
    model.fit(X_train, y_train)
    print("Vocabulary size:", len(model["tfidf"].vocabulary_))
    return model


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("language", choices=["english", "multilingual"])
    args = parser.parse_args()
    train_for_study(args.language)
