"""
Global configuration for the drug-receptor binding prediction pipeline.
"""
import os
from pathlib import Path
import torch

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
SRC_DIR = PROJECT_ROOT / "src"

# Stage-specific output directories
PROTEIN_OUTPUT_DIR = OUTPUTS_DIR / "protein_step"
LIGAND_OUTPUT_DIR = OUTPUTS_DIR / "ligand_step"
DATASET_OUTPUT_DIR = OUTPUTS_DIR / "dataset_step"
MODEL_OUTPUT_DIR = OUTPUTS_DIR / "model_step"
EVAL_OUTPUT_DIR = OUTPUTS_DIR / "eval_step"

# Cache directories
PROTEIN_CACHE_DIR = PROTEIN_OUTPUT_DIR / "cache" / "prot"
LIGAND_CACHE_DIR = LIGAND_OUTPUT_DIR / "cache" / "lig"

# Model configurations
ESM2_MODEL_NAME = "facebook/esm2_t6_8M_UR50D"  # 320-D embeddings
ESM2_EMBEDDING_DIM = 320

# Protein processing parameters
MIN_PROTEIN_LENGTH = 30
MAX_PROTEIN_LENGTH = 4096
VALID_AA_CHARS = set("ACDEFGHIKLMNPQRSTVWY")

# Ligand processing parameters
MAX_ATOMS = 100
CONFORMER_TIMEOUT = 30  # seconds per molecule
MAX_CONFORMER_ATTEMPTS = 5

# Dataset parameters
TRAIN_SPLIT = 0.8
VAL_SPLIT = 0.1
TEST_SPLIT = 0.1

# Training parameters
BATCH_SIZE = 32
LEARNING_RATE = 1e-4
MAX_EPOCHS = 100
EARLY_STOPPING_PATIENCE = 10
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# Random seeds for reproducibility
RANDOM_SEED = 42
TORCH_SEED = 42

# Logging
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# File patterns
TSV_PATTERN = "*.tsv"
REQUIRED_PROTEIN_COLUMN = "BindingDB Target Chain  Sequence"
REQUIRED_LIGAND_COLUMN = "Ligand SMILES"
AFFINITY_COLUMNS = ["Ki (nM)", "Kd (nM)", "IC50 (nM)", "EC50 (nM)"]

# QC flags
QC_FLAGS = {
    "OK": "OK",
    "TOO_SHORT": "TOO_SHORT",
    "TOO_LONG": "TOO_LONG", 
    "INVALID_CHARS": "INVALID_CHARS",
    "INVALID_SMILES": "INVALID_SMILES",
    "FAILED_3D": "FAILED_3D",
    "FAILED_MMFF": "FAILED_MMFF",
    "TOO_LARGE": "TOO_LARGE",
    "CONFORMER_TIMEOUT": "CONFORMER_TIMEOUT",
    "2D_FALLBACK": "2D_FALLBACK",
    "UFF_PARTIAL": "UFF_PARTIAL",
    "NO_OPTIMIZATION": "NO_OPTIMIZATION",
    "BASIC_3D": "BASIC_3D",
    "BASIC_3D_PARTIAL": "BASIC_3D_PARTIAL",
    "BASIC_3D_NO_OPT": "BASIC_3D_NO_OPT"
}
