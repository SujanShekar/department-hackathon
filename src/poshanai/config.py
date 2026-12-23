"""Central configuration for PoshanAI Module 2."""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
REFERENCE_DATA_DIR = DATA_DIR / "reference"
DOCS_DIR = ROOT_DIR / "docs"
REPORTS_DIR = ROOT_DIR / "reports"

SQLITE_DB_PATH = PROCESSED_DATA_DIR / "poshanai.db"
MLFLOW_TRACKING_URI = f"sqlite:///{(ROOT_DIR / 'mlflow.db').as_posix()}"
MLFLOW_EXPERIMENT_NAME = "poshanai-module2"

INDB_GITHUB_RAW_URL = (
    "https://github.com/lindsayjaacks/Indian-Nutrient-Databank-INDB-/raw/main/INDB.xlsx"
)
INDB_LOCAL_PATH = RAW_DATA_DIR / "INDB.xlsx"
ICMR_NIN_REF_PATH = REFERENCE_DATA_DIR / "icmr_nin_rda_2024.json"

RANDOM_SEED = 42
TARGET_AGE_MIN = 18
TARGET_AGE_MAX = 45
STABLE_WEIGHT_TOLERANCE_KG = 1.0
HORIZONS_WEEKS = (4, 8, 12)
