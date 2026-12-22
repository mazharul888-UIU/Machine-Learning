"""Central configuration for the PanicShield prototype."""

from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
MODEL_DIR = ROOT_DIR / "models"
REPORT_DIR = ROOT_DIR / "reports"
DEFAULT_TIMEZONE = "Asia/Dhaka"
RANDOM_SEED = 42
