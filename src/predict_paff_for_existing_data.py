#!/usr/bin/env python3
"""
Predict pAff values for existing data using a regression model trained on validation data.

This script:
1. Trains a regression model on validation data (503 samples with real pAff)
2. Uses the model to predict pAff for existing data (1,516 samples)
3. Combines all data with pAff values
4. Saves augmented dataset with pAff for all samples
"""

import sys
from pathlib import Path
import argparse

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
import pickle

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Paths
AUGMENTED_DATA = Path("data/interim/pair_features_augmented_with_labels.parquet")
AUGMENTED_DATA_WITH_PAFF = Path("data/interim/pair_features_augmented_with_paff.parquet")
PAFF_PREDICTOR_MODEL = Path("models/paff_predictor.pkl")

def train_paff_predictor(df_with_paff: pd.DataFrame, random_seed: int = 42):
    """Train a regression model to predict pAff from features."""
    print("\n" + "=" * 80)
    print("TRAINING pAff PREDICTOR MODEL")
    print("=" * 80)
    
    # Extract features and pAff
    feature_cols = [c for c in df_with_paff.columns if c.startswith(('rec_', 'tar_', 'drug_'))]
    X = df_with_paff[feature_cols].values.astype(np.float32)
    y = df_with_paff['pAff'].values.astype(np.float32)
    
    print(f"\nTraining data:")
    print(f"  Samples: {len(X)}")
    print(f"  Features: {X.shape[1]}")
    print(f"  pAff range: {y.min():.2f} - {y.max():.2f}")
    print(f"  pAff mean: {y.mean():.2f} ± {y.std():.2f}")
    
    # Split for validation
    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.2, random_state=random_seed
    )
    
    print(f"\nSplit:")
    print(f"  Train: {len(X_train)}")
    print(f"  Val: {len(X_val)}")
    
    # Train model
    print("\nTraining Random Forest Regressor...")
    model = RandomForestRegressor(
        n_estimators=100,
        max_depth=10,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=random_seed,
        n_jobs=-1
    )
    
    model.fit(X_train, y_train)
    
    # Evaluate
    y_train_pred = model.predict(X_train)
    y_val_pred = model.predict(X_val)
    
    train_rmse = np.sqrt(mean_squared_error(y_train, y_train_pred))
    train_mae = mean_absolute_error(y_train, y_train_pred)
    train_r2 = r2_score(y_train, y_train_pred)
    
    val_rmse = np.sqrt(mean_squared_error(y_val, y_val_pred))
    val_mae = mean_absolute_error(y_val, y_val_pred)
    val_r2 = r2_score(y_val, y_val_pred)
    
    print(f"\nModel Performance:")
    print(f"  Train RMSE: {train_rmse:.3f}")
    print(f"  Train MAE: {train_mae:.3f}")
    print(f"  Train R²: {train_r2:.3f}")
    print(f"  Val RMSE: {val_rmse:.3f}")
    print(f"  Val MAE: {val_mae:.3f}")
    print(f"  Val R²: {val_r2:.3f}")
    
    # Save model
    PAFF_PREDICTOR_MODEL.parent.mkdir(parents=True, exist_ok=True)
    with open(PAFF_PREDICTOR_MODEL, 'wb') as f:
        pickle.dump(model, f)
    
    print(f"\nModel saved to {PAFF_PREDICTOR_MODEL}")
    
    return model

def predict_paff_for_existing_data(
    model,
    df_without_paff: pd.DataFrame,
    feature_cols: list
):
    """Predict pAff for existing data using the trained model."""
    print("\n" + "=" * 80)
    print("PREDICTING pAff FOR EXISTING DATA")
    print("=" * 80)
    
    # Extract features
    X = df_without_paff[feature_cols].values.astype(np.float32)
    
    print(f"\nPredicting pAff for {len(X)} samples...")
    
    # Predict
    pAff_pred = model.predict(X)
    
    print(f"\nPredicted pAff statistics:")
    print(f"  Range: {pAff_pred.min():.2f} - {pAff_pred.max():.2f}")
    print(f"  Mean: {pAff_pred.mean():.2f} ± {pAff_pred.std():.2f}")
    
    return pAff_pred

def main():
    parser = argparse.ArgumentParser(description="Predict pAff for existing data")
    parser.add_argument("--data", type=Path, default=AUGMENTED_DATA,
                        help="Path to augmented data")
    parser.add_argument("--output", type=Path, default=AUGMENTED_DATA_WITH_PAFF,
                        help="Output path for data with pAff")
    parser.add_argument("--random_seed", type=int, default=42,
                        help="Random seed")
    
    args = parser.parse_args()
    
    print("=" * 80)
    print("PREDICTING pAff FOR ALL DATA")
    print("=" * 80)
    
    # Load data
    print(f"\nLoading data from {args.data}...")
    df = pd.read_parquet(args.data)
    print(f"  Total samples: {len(df)}")
    
    # Split into data with and without pAff
    df_with_paff = df[df['pAff'].notna()].copy()
    df_without_paff = df[df['pAff'].isna()].copy()
    
    print(f"\nData split:")
    print(f"  With pAff: {len(df_with_paff)} samples")
    print(f"  Without pAff: {len(df_without_paff)} samples")
    
    if len(df_with_paff) == 0:
        print("ERROR: No data with pAff values found!")
        return
    
    if len(df_without_paff) == 0:
        print("All data already has pAff values!")
        df.to_parquet(args.output, index=False)
        print(f"\nSaved to {args.output}")
        return
    
    # Get feature columns
    feature_cols = [c for c in df.columns if c.startswith(('rec_', 'tar_', 'drug_'))]
    print(f"\nFeature columns: {len(feature_cols)}")
    
    # Train pAff predictor
    model = train_paff_predictor(df_with_paff, args.random_seed)
    
    # Predict pAff for existing data
    pAff_pred = predict_paff_for_existing_data(model, df_without_paff, feature_cols)
    
    # Add predicted pAff to existing data
    df_without_paff = df_without_paff.copy()
    df_without_paff['pAff'] = pAff_pred
    df_without_paff['pAff_source'] = 'predicted'
    
    # Mark real pAff
    df_with_paff = df_with_paff.copy()
    df_with_paff['pAff_source'] = 'real'
    
    # Combine
    print("\n" + "=" * 80)
    print("COMBINING DATA WITH pAff")
    print("=" * 80)
    
    combined_df = pd.concat([df_with_paff, df_without_paff], ignore_index=True)
    
    print(f"\nCombined dataset:")
    print(f"  Total samples: {len(combined_df)}")
    print(f"  Real pAff: {(combined_df['pAff_source'] == 'real').sum()}")
    print(f"  Predicted pAff: {(combined_df['pAff_source'] == 'predicted').sum()}")
    print(f"  pAff range: {combined_df['pAff'].min():.2f} - {combined_df['pAff'].max():.2f}")
    print(f"  pAff mean: {combined_df['pAff'].mean():.2f} ± {combined_df['pAff'].std():.2f}")
    
    # Create binary labels from pAff
    print("\nCreating binary labels from pAff...")
    combined_df['label'] = (combined_df['pAff'] > 6.0).astype(float)
    
    print(f"  Positive labels: {combined_df['label'].sum():.0f} ({combined_df['label'].mean()*100:.1f}%)")
    print(f"  Negative labels: {(combined_df['label']==0).sum():.0f} ({(1-combined_df['label'].mean())*100:.1f}%)")
    
    # Save
    args.output.parent.mkdir(parents=True, exist_ok=True)
    combined_df.to_parquet(args.output, index=False)
    
    print("\n" + "=" * 80)
    print("COMPLETE")
    print("=" * 80)
    print(f"\nOutput saved to: {args.output}")
    print(f"pAff predictor model saved to: {PAFF_PREDICTOR_MODEL}")

if __name__ == "__main__":
    main()







