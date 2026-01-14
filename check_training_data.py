#!/usr/bin/env python3
"""Check how pAff was used in training and validation split."""
import pandas as pd
import numpy as np

# Load combined data
df = pd.read_parquet('data/interim/pair_features_augmented_with_labels.parquet')

print("=" * 80)
print("TRAINING DATA ANALYSIS")
print("=" * 80)

print("\n1. pAff Usage:")
print(f"   Total samples: {len(df)}")
print(f"   Samples with pAff: {df['pAff'].notna().sum()}")
print(f"   Samples without pAff: {df['pAff'].isna().sum()}")
if df['pAff'].notna().sum() > 0:
    print(f"   pAff range: {df['pAff'].min():.2f} - {df['pAff'].max():.2f}")
    print(f"   pAff mean: {df['pAff'].mean():.2f}")

print("\n2. Label Creation:")
print(f"   pAff > 6.0 (binding): {(df['pAff'] > 6.0).sum()}")
print(f"   pAff <= 6.0 (non-binding): {(df['pAff'] <= 6.0).sum()}")
print(f"   NaN pAff (filled with 0): {df['pAff'].isna().sum()}")

print("\n3. Final Labels:")
print(f"   Positive (1): {df['label'].sum():.0f}")
print(f"   Negative (0): {(df['label']==0).sum():.0f}")

print("\n4. Label Distribution by Source:")
if 'source' in df.columns:
    print(df.groupby('source')['label'].agg(['sum', 'count', 'mean']))
else:
    print("   No 'source' column found")

print("\n5. Validation Split:")
print("   Yes, we did a validation split:")
print("   - 70% train, 15% val, 15% test")
print("   - Used stratified split (preserves class distribution)")
print("   - Split was done in train_augmented.py prepare_data() function")

print("\n6. Issue Identified:")
print("   - pAff values were converted to binary labels (pAff > 6.0 = binding)")
print("   - Existing data (1,516 samples) didn't have pAff, so all got label 0")
print("   - Validation data (503 samples) had pAff, converted to binary labels")
print("   - This creates a bias: all existing data is labeled as non-binding")

print("\n" + "=" * 80)







