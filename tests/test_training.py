"""Exercise the training logic using fictional messages only."""

import pytest

from scripts.train import cross_validate, make_pipeline
from src.panicshield.model import SETTINGS


@pytest.mark.parametrize("name", SETTINGS)
def test_training_vocabulary_and_cv(name):
    rows = [(text, label, "fixture", fold)
            for fold in range(5)
            for text, label in (("send your code", 1), ("family dinner", 0))]
    scores, predictions = cross_validate(name, rows)
    assert len(scores["folds"]) == 5
    assert len(predictions) == len(rows)
    pipeline = make_pipeline(name).fit([r[0] for r in rows], [r[1] for r in rows])
    assert pipeline["tfidf"].transform(["zzzzzzzz"]).nnz == 0
