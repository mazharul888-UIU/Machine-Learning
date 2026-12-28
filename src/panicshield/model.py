"""Load only the locally built PanicShield artifact. No training at runtime."""

from functools import lru_cache
from hashlib import sha256
from importlib.metadata import version
import io
import json
from pathlib import Path
import platform

from src.panicshield.normalize import normalize


ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "models"
MANIFEST = MODELS / "manifest.json"
ARTIFACT = MODELS / "smishing.joblib"
FREEZE = MODELS / "frozen.json"
LABELS = {"smishing": 1, "normal": 0, "promo": 0, "ham": 0, "spam": None, "general spam": None}
THRESHOLD = 0.5
SEED = 42
SETTINGS = {
    "word": {"analyzer": "word", "ngram_range": [1, 2]},
    "character": {"analyzer": "char_wb", "ngram_range": [3, 5]},
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def config(name: str) -> dict:
    files = [*sorted((ROOT / "src/panicshield").glob("*.py")), ROOT / "app.py",
             ROOT / "scripts/train.py", ROOT / "scripts/evaluate.py", ROOT / "scripts/split_data.py",
             ROOT / "scripts/audit_data.py"]
    return {
        "name": name, "threshold": THRESHOLD, "labels": LABELS,
        "preprocessing": "src.panicshield.normalize.normalize",
        "tfidf": {**SETTINGS[name], "min_df": 2, "sublinear_tf": True, "max_features": 40000},
        "classifier": {"class_weight": "balanced", "random_state": SEED, "max_iter": 1000,
                       "solver": "liblinear", "C": 1.0},
        "versions": {"python": platform.python_version(), **{
            pkg: version(pkg) for pkg in ("scikit-learn", "joblib", "numpy", "scipy")
        }},
        "code": {p.relative_to(ROOT).as_posix(): digest(p) for p in files},
    }


@lru_cache(maxsize=1)
def _load(expected_hash: str, modified_ns: int):
    import joblib

    payload = ARTIFACT.read_bytes()
    if sha256(payload).hexdigest() != expected_hash:
        raise ValueError("Model hash mismatch")
    return joblib.load(io.BytesIO(payload))


def load_model(*, for_inference=False):
    """Check the full experiment for evaluation and the prediction contract for the UI."""
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if FREEZE.exists() and json.loads(FREEZE.read_text(encoding="utf-8"))["manifest"] != digest(MANIFEST):
        raise ValueError("Frozen manifest mismatch")
    saved = manifest["settings"].copy()
    current = config(saved["name"])
    if for_inference:
        # Presentation changes do not affect the trained pipeline's inputs.
        for settings in (saved, current):
            path = "src/panicshield/normalize.py"
            settings["code"] = {path: settings["code"][path]}
    if saved != current:
        raise ValueError("Model settings, code or dependencies changed")
    return _load(manifest["artifact_sha256"], ARTIFACT.stat().st_mtime_ns), manifest


def predict(text: str) -> tuple[str, str]:
    from src.panicshield.multilingual import clean, is_multilingual, load_multilingual

    use_multilingual = is_multilingual(normalize(text))
    cleaned = clean(text) if use_multilingual else normalize(text)
    try:
        if use_multilingual:
            pipeline, manifest = load_multilingual()
        else:
            pipeline, manifest = load_model(for_inference=True)
    except FileNotFoundError:
        return "Not ready yet", "The required local classifier is missing."
    except Exception:
        return "Not ready yet", "The local model or its configuration could not be verified."
    if cleaned.rstrip(".,;!?)}") == "[URL]":
        return "More text needed", "Paste the SMS around the link. The model masks web addresses."
    features = pipeline["tfidf"].transform([cleaned])
    if features.nnz == 0:
        return "Inconclusive", "The classifier did not recognize the wording. Try the full SMS."
    probability = pipeline["classifier"].predict_proba(features)[0, 1]
    if probability >= manifest["settings"]["threshold"]:
        return "Possible smishing", "The text classifier flagged this message for review."
    return "No phishing flag", "The classifier found no strong signal. The sender remains unverified."
