"""Local Bangla, Banglish and mixed SMS classifier."""

from functools import lru_cache
from hashlib import sha256
import io
import json
import re
import unicodedata

from src.panicshield.model import MODELS, ROOT, config, digest
from src.panicshield.normalize import normalize


DIRECTORY = MODELS / "multilingual"
ARTIFACT = DIRECTORY / "smishing.joblib"
MANIFEST = DIRECTORY / "manifest.json"
FROZEN = DIRECTORY / "frozen.json"
BANGLA = re.compile(r"[\u0980-\u09ff]")
BANGLISH = re.compile(
    r"\b(?:apni|apnar|apnake|amar|amader|ami|tumi|tomar|taka|paben|pabe|paisen|"
    r"jitechen|jitsen|korun|koren|korben|korte|koro|korle|kore|diye|din|den|"
    r"pawa|peyechen|hobe|hoyeche|hoyese|kache|theke|jonno|janno|"
    r"ekhon|ajke|kalke|klke|kivabe|kothay|bikash|pur[o]?skar|bujhte|pathan|pathaben|"
    r"lagbe|lagche|dekhun|janan|kono|kintu|abar|ache|ase|chilo|chilen|dhonnobad)\b",
    re.I,
)


def is_multilingual(text: str) -> bool:
    return bool(BANGLA.search(text) or BANGLISH.search(text))


def clean(text: str) -> str:
    return normalize(unicodedata.normalize("NFC", text))


def settings(name: str) -> dict:
    result = config(name)
    if name == "word":
        result["tfidf"]["token_pattern"] = r"(?u)[\w\u0980-\u09ff]+"
    result["preprocessing"] = "src.panicshield.multilingual.clean"
    result["code"]["scripts/train_multilingual.py"] = digest(ROOT / "scripts/train_multilingual.py")
    return result


@lru_cache(maxsize=1)
def _load(artifact_hash: str, modified_ns: int):
    import joblib

    payload = ARTIFACT.read_bytes()
    if sha256(payload).hexdigest() != artifact_hash:
        raise ValueError("Multilingual artifact hash mismatch.")
    return joblib.load(io.BytesIO(payload))


def load_multilingual():
    """Verify the frozen local run before loading the classifier."""
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    frozen = json.loads(FROZEN.read_text(encoding="utf-8"))
    if frozen["manifest"] != digest(MANIFEST) or frozen["version"] != manifest["version"]:
        raise ValueError("Multilingual manifest mismatch.")
    saved = manifest["settings"]
    current = settings(saved["name"])
    for key in ("preprocessing", "threshold", "versions", "tfidf", "classifier", "labels"):
        if current[key] != saved[key]:
            raise ValueError("Multilingual configuration changed.")
    for path in ("src/panicshield/normalize.py", "src/panicshield/multilingual.py"):
        if saved["code"][path] != current["code"][path]:
            raise ValueError("Multilingual preprocessing changed.")
    return _load(manifest["artifact_sha256"], ARTIFACT.stat().st_mtime_ns), manifest
