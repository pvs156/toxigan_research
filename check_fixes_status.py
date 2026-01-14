#!/usr/bin/env python3
"""Check status of all fixes."""
import pandas as pd
import numpy as np
from pathlib import Path

print("=" * 80)
print("CHECKING STATUS OF ALL FIXES")
print("=" * 80)

# Load the training dataset
data_path = Path("data/interim/pair_features_all_sources.parquet")
if not data_path.exists():
    print(f"\nERROR: Dataset not found: {data_path}")
    exit(1)

df = pd.read_parquet(data_path)
print(f"\nDataset: {data_path}")
print(f"Total samples: {len(df)}")

# Fix 1: Restore drug features
print("\n" + "=" * 80)
print("FIX 1: Restore Drug Features")
print("=" * 80)

feature_cols = [c for c in df.columns if c.startswith(('rec_', 'tar_', 'drug_'))]
rec_cols = [c for c in feature_cols if c.startswith('rec_')]
tar_cols = [c for c in feature_cols if c.startswith('tar_')]
drug_cols = [c for c in feature_cols if c.startswith('drug_')]

print(f"Receptor features: {len(rec_cols)}")
print(f"Target features: {len(tar_cols)}")
print(f"Drug features: {len(drug_cols)}")
print(f"Total features: {len(feature_cols)}")

if len(drug_cols) > 0:
    print("\n[OK] Drug features ARE present")
    print(f"     Number of drug features: {len(drug_cols)}")
else:
    print("\n[NOT FIXED] Drug features are MISSING")
    print("     Need to merge drug embeddings from models/drug_embeddings.parquet")

# Fix 2: Use better labels
print("\n" + "=" * 80)
print("FIX 2: Use Better Labels")
print("=" * 80)

has_label = 'label' in df.columns
has_paff = 'pAff' in df.columns
has_source = 'source' in df.columns

print(f"Has 'label' column: {has_label}")
print(f"Has 'pAff' column: {has_paff}")
print(f"Has 'source' column: {has_source}")

if has_source:
    sources = df['source'].value_counts()
    print(f"\nData sources:")
    for source, count in sources.items():
        print(f"  - {source or '(empty)'}: {count} samples")
    
    # Check if we have real biological interaction data
    has_validation = 'validation' in sources.index
    has_bindingdb = 'bindingdb' in sources.index
    
    if has_validation or has_bindingdb:
        print("\n[PARTIAL] Some real biological data present")
        print("     But labels are based on pAff threshold, not real interactions")
        print("     Need to use BioGRID/DrugBank interactions for labels")
    else:
        print("\n[NOT FIXED] No real biological interaction data in labels")
else:
    print("\n[NOT FIXED] No 'source' column to track data origin")

# Check if we're using pAff threshold or real interactions
if has_label and has_paff:
    # Check label distribution
    label_dist = df['label'].value_counts()
    print(f"\nLabel distribution:")
    print(f"  Positive (1): {label_dist.get(1, 0)}")
    print(f"  Negative (0): {label_dist.get(0, 0)}")
    
    # Check if labels match pAff threshold
    if has_paff:
        paff_threshold = 5.0
        expected_labels = (df['pAff'] > paff_threshold).astype(int)
        matches = (df['label'] == expected_labels).sum()
        match_pct = matches / len(df) * 100
        
        if match_pct > 95:
            print(f"\n[NOT FIXED] Labels are based on pAff threshold (>{paff_threshold})")
            print(f"     {match_pct:.1f}% of labels match pAff threshold")
            print("     Need to use real biological interactions instead")
        else:
            print(f"\n[OK] Labels may use real interactions ({match_pct:.1f}% match threshold)")

# Fix 3: Fix model architecture
print("\n" + "=" * 80)
print("FIX 3: Fix Model Architecture")
print("=" * 80)

# Check what the model expects vs what we have
expected_dim_230 = 230  # Original model
expected_dim_290 = 290  # With drug features (162 + 128)

actual_dim = len(feature_cols)
print(f"Actual feature dimension: {actual_dim}")
print(f"Expected (with drug): {expected_dim_290}")
print(f"Expected (original): {expected_dim_230}")

# Check train_augmented.py
train_script = Path("src/train_augmented.py")
if train_script.exists():
    with open(train_script, 'r') as f:
        content = f.read()
        if 'input_dim = X_train.shape[1]' in content:
            print("\n[OK] Model architecture adapts to input dimension")
            print("     Uses dynamic input_dim based on features")
        else:
            print("\n[CHECK] Model architecture may be fixed - need to verify")

if actual_dim == expected_dim_290:
    print("\n[OK] Feature dimension matches expected (290D with drug features)")
elif actual_dim == expected_dim_230:
    print("\n[OK] Feature dimension matches expected (230D normalized)")
elif actual_dim == 162:
    print("\n[NOT FIXED] Feature dimension is 162D (missing drug features)")
    print("     Need to add 128 drug features to get 290D")
else:
    print(f"\n[CHECK] Feature dimension is {actual_dim}D (unexpected)")
    print("     Need to verify if this is correct")

# Fix 4: Validate results
print("\n" + "=" * 80)
print("FIX 4: Validate Results")
print("=" * 80)

# Check for validation scripts
validation_scripts = [
    Path("validate_esr_nsaid_predictions.py"),
    Path("src/evaluate_augmented_model.py"),
    Path("src/training/evaluate_real.py")
]

found_validation = False
for script in validation_scripts:
    if script.exists():
        print(f"[OK] Validation script exists: {script}")
        found_validation = True

if not found_validation:
    print("[NOT FIXED] No validation scripts found")

# Check if we have BioGRID/DrugBank data for validation
biogrid_path = Path("data/external/biogrid_interactions.csv")
drugbank_path = Path("data/external/drugbank_interactions.csv")

has_biogrid = biogrid_path.exists()
has_drugbank = drugbank_path.exists()

print(f"\nBioGRID data available: {has_biogrid}")
print(f"DrugBank data available: {has_drugbank}")

if has_biogrid or has_drugbank:
    print("[OK] Have external validation data available")
else:
    print("[PARTIAL] No external validation data found")
    print("     Can still validate against known interactions in literature")

# Summary
print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)

fixes_status = {
    "Fix 1: Drug Features": "OK" if len(drug_cols) > 0 else "NOT FIXED",
    "Fix 2: Better Labels": "PARTIAL" if has_source else "NOT FIXED",
    "Fix 3: Model Architecture": "OK" if 'input_dim = X_train.shape[1]' in open(train_script).read() else "CHECK",
    "Fix 4: Validate Results": "OK" if found_validation else "NOT FIXED"
}

for fix, status in fixes_status.items():
    print(f"{fix}: {status}")

print("\n" + "=" * 80)


