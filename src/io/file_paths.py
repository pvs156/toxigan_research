from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
PROCESSED = ROOT / "data" / "processed"
MODELS = ROOT / "models"
REPORTS = ROOT / "reports"

ESR_PAIRS = RAW / "ESR_pairs_from_drug_targets.csv"
SMILES = RAW / "smiles_drugs.csv"
FASTA = RAW / "drug_targets.fasta"

PROT_FEATS = INTERIM / "protein_features.parquet"
FEATURE_REPORT = INTERIM / "feature_report.md"
PAIR_FEATS = INTERIM / "pair_features.parquet"
PAIR_SUMMARY = INTERIM / "pair_summary.md"

# Training data paths
X_TRAIN = PROCESSED / "X_train.npy"
X_VAL = PROCESSED / "X_val.npy"
X_TEST = PROCESSED / "X_test.npy"
Y_TRAIN = PROCESSED / "y_train.npy"
Y_VAL = PROCESSED / "y_val.npy"
Y_TEST = PROCESSED / "y_test.npy"
SCALER = MODELS / "scaler.pkl"

# Model paths
HORMONET_MODEL = MODELS / "hormonet_baseline.pt"

# Report paths
TRAINING_METRICS = REPORTS / "training_metrics.md"
CONFUSION_MATRIX = REPORTS / "confusion_matrix.png"

def ensure_dirs():
    INTERIM.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    MODELS.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

