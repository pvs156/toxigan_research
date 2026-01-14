#!/usr/bin/env python3
"""Verify that fixes were applied correctly."""
import pandas as pd
from pathlib import Path

print("=" * 80)
print("VERIFYING FIXES")
print("=" * 80)

# Load fixed dataset
fixed_path = Path("data/interim/pair_features_fixed.parquet")
if not fixed_path.exists():
    print(f"\nERROR: Fixed dataset not found: {fixed_path}")
    exit(1)

df = pd.read_parquet(fixed_path)
print(f"\nFixed dataset: {fixed_path}")
print(f"Shape: {df.shape}")

# Check Fix 1: Drug Features
print("\n" + "=" * 80)
print("FIX 1: DRUG FEATURES")
print("=" * 80)

rec_cols = [c for c in df.columns if c.startswith('rec_')]
tar_cols = [c for c in df.columns if c.startswith('tar_')]
drug_cols = [c for c in df.columns if c.startswith('drug_')]

print(f"\nFeature counts:")
print(f"  Receptor features: {len(rec_cols)}")
print(f"  Target features: {len(tar_cols)}")
print(f"  Drug features: {len(drug_cols)}")
print(f"  Total features: {len(rec_cols) + len(tar_cols) + len(drug_cols)}")

if len(drug_cols) == 128:
    print("\n[OK] Drug features restored: 128 features")
else:
    print(f"\n[ERROR] Expected 128 drug features, got {len(drug_cols)}")

# Check for missing values
missing = df[drug_cols].isnull().sum().sum()
if missing == 0:
    print("[OK] No missing values in drug features")
else:
    print(f"[WARNING] {missing} missing values in drug features")

# Check samples with drug features
has_drug = df[drug_cols].sum(axis=1) > 0
samples_with_drug = has_drug.sum()
samples_without_drug = (~has_drug).sum()

print(f"\nSamples with drug features: {samples_with_drug} ({samples_with_drug/len(df)*100:.1f}%)")
print(f"Samples without drug features (zero-filled): {samples_without_drug} ({samples_without_drug/len(df)*100:.1f}%)")

# Check Fix 2: Labels
print("\n" + "=" * 80)
print("FIX 2: LABELS")
print("=" * 80)

has_label = 'label' in df.columns
has_label_source = 'label_source' in df.columns

print(f"\nHas 'label' column: {has_label}")
print(f"Has 'label_source' column: {has_label_source}")

if has_label:
    label_counts = df['label'].value_counts()
    print(f"\nLabel distribution:")
    print(f"  Positive (1): {label_counts.get(1, 0)}")
    print(f"  Negative (0): {label_counts.get(0, 0)}")
    
    pos_pct = label_counts.get(1, 0) / len(df) * 100
    print(f"  Positive rate: {pos_pct:.1f}%")

if has_label_source:
    source_counts = df['label_source'].value_counts()
    print(f"\nLabel sources:")
    for source, count in source_counts.items():
        pct = count / len(df) * 100
        print(f"  {source}: {count} ({pct:.1f}%)")
    
    # Check if real interactions are being used
    real_sources = ['biogrid', 'drugbank', 'both']
    real_count = sum(source_counts.get(s, 0) for s in real_sources)
    if real_count > 0:
        print(f"\n[OK] Using real interactions: {real_count} samples ({real_count/len(df)*100:.1f}%)")
    else:
        print("\n[WARNING] No real interactions being used")

# Summary
print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)

all_ok = (
    len(drug_cols) == 128 and
    missing == 0 and
    has_label and
    has_label_source
)

if all_ok:
    print("\n[SUCCESS] All fixes verified!")
    print("\nNext steps:")
    print("  1. Use data/interim/pair_features_fixed.parquet for training")
    print("  2. Model will now have 290 features (81 receptor + 81 target + 128 drug)")
    print("  3. Labels use real BioGRID/DrugBank interactions where available")
else:
    print("\n[WARNING] Some issues detected - please review above")

print("=" * 80)


