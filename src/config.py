"""Konfigurasi terpusat agar pipeline UTS dan UAS memakai parameter yang sama."""
from pathlib import Path

SEED = 42

ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "data" / "raw" / "fast_intent_raw.csv"
INTERIM_CSV = ROOT / "data" / "interim" / "fast_intent_clean.csv"
PROCESSED_DIR = ROOT / "data" / "processed"
ARTIFACT_DIR = ROOT / "artifacts"
FIG_DIR = ROOT / "reports" / "figures"
SLANG_CSV = ROOT / "resources" / "slang_dict.csv"

# Proporsi split berbasis KELOMPOK (group_id), per intent:
# 1 kelompok -> test, 1 kelompok -> validation, sisanya -> train.
N_TEST_GROUPS_PER_INTENT = 1
N_VAL_GROUPS_PER_INTENT = 1

# Parameter TF-IDF (representasi UTS)
TFIDF_PARAMS = dict(
    ngram_range=(1, 2),
    min_df=1,
    sublinear_tf=True,
    lowercase=False,                       # sudah di-lowercase saat preprocessing
    token_pattern=r"(?u)<\w+>|\b\w+\b",    # pertahankan placeholder <nim>, <phone>, ...
)
