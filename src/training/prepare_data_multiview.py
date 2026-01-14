"""
Data preparation for multi-view training (protein + drug features).
"""
from __future__ import annotations
import pandas as pd
import numpy as np
import pickle
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from pathlib import Path

from ..io.file_paths import INTERIM, PROCESSED, MODELS, ensure_dirs

PAIR_FEATS_WITH_DRUGS = INTERIM / "pair_features_with_drugs.parquet"
X_TRAIN_MV = PROCESSED / "X_train_multiview.npy"
X_VAL_MV = PROCESSED / "X_val_multiview.npy"
X_TEST_MV = PROCESSED / "X_test_multiview.npy"
Y_TRAIN_MV = PROCESSED / "y_train_multiview.npy"
Y_VAL_MV = PROCESSED / "y_val_multiview.npy"
Y_TEST_MV = PROCESSED / "y_test_multiview.npy"
SCALER_MV = MODELS / "scaler_multiview.pkl"

def prepare_data_multiview(random_seed=42):
    """
    Prepare multi-view training data with drug features.
    
    Returns split statistics as a dict.
    """
    ensure_dirs()
    np.random.seed(random_seed)
    
    print("Loading pairwise features with drug embeddings...")
    df = pd.read_parquet(PAIR_FEATS_WITH_DRUGS)
    print(f"Loaded {len(df)} pairs with {len(df.columns)} columns")
    
    # Identify feature columns
    feature_cols = [c for c in df.columns if c.startswith(('rec_', 'tar_', 'drug_'))]
    metadata_cols = [c for c in df.columns if c not in feature_cols]
    
    print(f"\nFeature columns: {len(feature_cols)}")
    print(f"Metadata columns: {len(metadata_cols)} - {metadata_cols}")
    
    # Extract features
    X = df[feature_cols].values.astype(np.float32)
    print(f"\nFeature matrix shape: {X.shape}")
    
    # Check for missing values
    missing = np.isnan(X).sum()
    print(f"Missing values: {missing}")
    assert missing == 0, "Found missing values in features!"
    
    # Create synthetic binary labels (same as before - replace with real labels later)
    y = np.random.randint(0, 2, size=len(df)).astype(np.float32)
    print(f"\nSynthetic labels created: {len(y)} samples")
    print(f"Class distribution: 0={np.sum(y==0)}, 1={np.sum(y==1)}")
    
    # Split: 70% train, 15% val, 15% test
    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=0.30, random_state=random_seed, stratify=y
    )
    
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.50, random_state=random_seed, stratify=y_temp
    )
    
    print(f"\nData split:")
    print(f"  Train: {len(X_train)} samples ({len(X_train)/len(X)*100:.1f}%)")
    print(f"  Val:   {len(X_val)} samples ({len(X_val)/len(X)*100:.1f}%)")
    print(f"  Test:  {len(X_test)} samples ({len(X_test)/len(X)*100:.1f}%)")
    
    # Standardize features
    print("\nStandardizing features...")
    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train)
    X_val = scaler.transform(X_val)
    X_test = scaler.transform(X_test)
    
    # Verify standardization
    train_mean = X_train.mean(axis=0).mean()
    train_std = X_train.std(axis=0).mean()
    print(f"Train set after standardization:")
    print(f"  Mean: {train_mean:.6f} (should be ~0)")
    print(f"  Std:  {train_std:.6f} (should be ~1)")
    
    # Save all arrays
    print("\nSaving preprocessed data...")
    np.save(X_TRAIN_MV, X_train)
    np.save(X_VAL_MV, X_val)
    np.save(X_TEST_MV, X_test)
    np.save(Y_TRAIN_MV, y_train)
    np.save(Y_VAL_MV, y_val)
    np.save(Y_TEST_MV, y_test)
    
    # Save scaler
    with open(SCALER_MV, 'wb') as f:
        pickle.dump(scaler, f)
    
    print(f"\nSaved:")
    print(f"  X_train: {X_TRAIN_MV}")
    print(f"  X_val:   {X_VAL_MV}")
    print(f"  X_test:  {X_TEST_MV}")
    print(f"  y_train: {Y_TRAIN_MV}")
    print(f"  y_val:   {Y_VAL_MV}")
    print(f"  y_test:  {Y_TEST_MV}")
    print(f"  Scaler:  {SCALER_MV}")
    
    stats = {
        'n_samples': len(df),
        'n_features': len(feature_cols),
        'n_train': len(X_train),
        'n_val': len(X_val),
        'n_test': len(X_test),
        'train_mean': float(train_mean),
        'train_std': float(train_std),
        'class_0': int(np.sum(y==0)),
        'class_1': int(np.sum(y==1)),
    }
    
    print("\n[OK] Multi-view data preparation complete!")
    return stats

if __name__ == "__main__":
    stats = prepare_data_multiview()
    print("\nFinal statistics:")
    for key, val in stats.items():
        print(f"  {key}: {val}")




















