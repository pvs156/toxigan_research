from __future__ import annotations
import pandas as pd
import numpy as np
import pickle
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from ..io.file_paths import (
    PAIR_FEATS, X_TRAIN, X_VAL, X_TEST,
    Y_TRAIN, Y_VAL, Y_TEST, SCALER, ensure_dirs
)

def prepare_data(random_seed=42):
    """
    Load pairwise features, create synthetic labels, normalize, and split.
    
    Returns split statistics as a dict.
    """
    ensure_dirs()
    np.random.seed(random_seed)
    
    print("Loading pairwise features...")
    df = pd.read_parquet(PAIR_FEATS)
    print(f"Loaded {len(df)} pairs with {len(df.columns)} columns")
    
    # Identify feature columns (all numeric columns starting with rec_ or tar_)
    feature_cols = [c for c in df.columns if c.startswith('rec_') or c.startswith('tar_')]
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
    
    # Create synthetic binary labels (random for now - replace with real labels later)
    # Using balanced classes
    y = np.random.randint(0, 2, size=len(df)).astype(np.float32)
    print(f"\nSynthetic labels created: {len(y)} samples")
    print(f"Class distribution: 0={np.sum(y==0)}, 1={np.sum(y==1)}")
    
    # Split: 70% train, 15% val, 15% test
    # First split: 70% train, 30% temp
    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=0.30, random_state=random_seed, stratify=y
    )
    
    # Second split: split temp into 50-50 (val and test)
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.50, random_state=random_seed, stratify=y_temp
    )
    
    print(f"\nData split:")
    print(f"  Train: {len(X_train)} samples ({len(X_train)/len(X)*100:.1f}%)")
    print(f"  Val:   {len(X_val)} samples ({len(X_val)/len(X)*100:.1f}%)")
    print(f"  Test:  {len(X_test)} samples ({len(X_test)/len(X)*100:.1f}%)")
    
    # Standardize features (fit on train, transform all)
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
    np.save(X_TRAIN, X_train)
    np.save(X_VAL, X_val)
    np.save(X_TEST, X_test)
    np.save(Y_TRAIN, y_train)
    np.save(Y_VAL, y_val)
    np.save(Y_TEST, y_test)
    
    # Save scaler
    with open(SCALER, 'wb') as f:
        pickle.dump(scaler, f)
    
    print(f"\nSaved:")
    print(f"  X_train: {X_TRAIN}")
    print(f"  X_val:   {X_VAL}")
    print(f"  X_test:  {X_TEST}")
    print(f"  y_train: {Y_TRAIN}")
    print(f"  y_val:   {Y_VAL}")
    print(f"  y_test:  {Y_TEST}")
    print(f"  Scaler:  {SCALER}")
    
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
    
    print("\n[OK] Data preparation complete!")
    return stats

if __name__ == "__main__":
    stats = prepare_data()
    print("\nFinal statistics:")
    for key, val in stats.items():
        print(f"  {key}: {val}")




















