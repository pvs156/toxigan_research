#!/usr/bin/env python3
"""
Evaluate the fixed model on the held-out test set.

This script:
1. Loads the trained fixed model (with drug features)
2. Loads the test set from fixed training data
3. Makes predictions
4. Calculates metrics (accuracy, AUC, precision, recall, F1)
5. Saves evaluation results
"""

import sys
from pathlib import Path
import argparse

import pandas as pd
import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import accuracy_score, roc_auc_score, precision_score, recall_score, f1_score, confusion_matrix
import pickle
import json

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from src.training.model_multiview import HormoNetMultiView
    from src.io.file_paths import PROCESSED, MODELS, REPORTS, ensure_dirs
except ImportError:
    # Define paths directly
    ROOT = Path(__file__).resolve().parents[1]
    PROCESSED = ROOT / "data" / "processed"
    MODELS = ROOT / "models"
    REPORTS = ROOT / "reports"
    
    def ensure_dirs():
        PROCESSED.mkdir(parents=True, exist_ok=True)
        MODELS.mkdir(parents=True, exist_ok=True)
        REPORTS.mkdir(parents=True, exist_ok=True)
    
    # Import model
    sys.path.insert(0, str(Path(__file__).parent))
    from training.model_multiview import HormoNetMultiView

# Default paths
X_TEST_FIXED = PROCESSED / "X_test_fixed.npy"
Y_TEST_FIXED = PROCESSED / "y_test_fixed.npy"
SCALER_FIXED = MODELS / "scaler_fixed.pkl"
MODEL_FIXED = MODELS / "hormonet_fixed.pt"
OUTPUT_DIR = REPORTS / "evaluation_fixed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def main():
    parser = argparse.ArgumentParser(description="Evaluate fixed model on test set")
    parser.add_argument("--model", type=Path, default=MODEL_FIXED,
                       help="Path to trained model")
    parser.add_argument("--scaler", type=Path, default=SCALER_FIXED,
                       help="Path to scaler")
    parser.add_argument("--X_test", type=Path, default=X_TEST_FIXED,
                       help="Path to test features")
    parser.add_argument("--y_test", type=Path, default=Y_TEST_FIXED,
                       help="Path to test labels")
    parser.add_argument("--output_dir", type=Path, default=OUTPUT_DIR,
                       help="Output directory for results")
    
    args = parser.parse_args()
    
    ensure_dirs()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 80)
    print("EVALUATING FIXED MODEL ON TEST SET")
    print("=" * 80)
    
    # Load test data
    print("\nLoading test data...")
    if not args.X_test.exists() or not args.y_test.exists():
        print(f"Error: Test data not found!")
        print(f"  X_test: {args.X_test}")
        print(f"  y_test: {args.y_test}")
        print("\nPlease run training first to generate test data.")
        return
    
    X_test = np.load(args.X_test)
    y_test = np.load(args.y_test)
    
    print(f"  Test samples: {len(X_test)}")
    print(f"  Features: {X_test.shape[1]}")
    print(f"  Positive labels: {y_test.sum()} ({y_test.mean()*100:.1f}%)")
    print(f"  Negative labels: {(1-y_test).sum()} ({(1-y_test).mean()*100:.1f}%)")
    
    # Load scaler
    print("\nLoading scaler...")
    with open(args.scaler, 'rb') as f:
        scaler = pickle.load(f)
    
    # Scale test data
    X_test_scaled = scaler.transform(X_test)
    
    # Load model
    print("\nLoading model...")
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"  Using device: {device}")
    
    input_dim = X_test.shape[1]
    model = HormoNetMultiView(input_dim=input_dim, hidden_dims=[256, 128, 64]).to(device)
    
    # Remove sigmoid if using BCEWithLogitsLoss (check state dict)
    state_dict = torch.load(args.model, map_location=device)
    model.load_state_dict(state_dict, strict=False)
    model.eval()
    
    print(f"  Model parameters: {sum(p.numel() for p in model.parameters()):,}")
    print(f"  Input dimension: {input_dim}")
    
    # Make predictions
    print("\nMaking predictions...")
    X_tensor = torch.FloatTensor(X_test_scaled).to(device)
    
    with torch.no_grad():
        outputs = model(X_tensor)
        if outputs.dim() > 1:
            outputs = outputs.squeeze()
        # Apply sigmoid to get probabilities
        probs = torch.sigmoid(outputs).cpu().numpy()
        preds = (probs > 0.5).astype(int)
    
    # Calculate metrics
    print("\n" + "=" * 80)
    print("EVALUATION METRICS")
    print("=" * 80)
    
    accuracy = accuracy_score(y_test, preds)
    precision = precision_score(y_test, preds, zero_division=0)
    recall = recall_score(y_test, preds, zero_division=0)
    f1 = f1_score(y_test, preds, zero_division=0)
    
    try:
        auc = roc_auc_score(y_test, probs)
    except ValueError:
        auc = 0.5
    
    print(f"\nAccuracy:  {accuracy:.4f}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall:    {recall:.4f}")
    print(f"F1 Score:  {f1:.4f}")
    print(f"AUC:       {auc:.4f}")
    
    # Confusion matrix
    cm = confusion_matrix(y_test, preds)
    print(f"\nConfusion Matrix:")
    print(f"                Predicted")
    print(f"              Negative  Positive")
    print(f"Actual Negative   {cm[0,0]:4d}      {cm[0,1]:4d}")
    print(f"       Positive   {cm[1,0]:4d}      {cm[1,1]:4d}")
    
    # Save results
    print("\n" + "=" * 80)
    print("SAVING RESULTS")
    print("=" * 80)
    
    # Save metrics
    metrics = {
        'accuracy': float(accuracy),
        'precision': float(precision),
        'recall': float(recall),
        'f1_score': float(f1),
        'auc': float(auc),
        'confusion_matrix': cm.tolist(),
        'test_samples': int(len(y_test)),
        'positive_samples': int(y_test.sum()),
        'negative_samples': int((1-y_test).sum()),
        'positive_predictions': int(preds.sum()),
        'negative_predictions': int((1-preds).sum()),
        'input_dimension': int(input_dim)
    }
    
    metrics_file = args.output_dir / "evaluation_metrics.json"
    with open(metrics_file, 'w') as f:
        json.dump(metrics, f, indent=2)
    print(f"  Metrics saved to: {metrics_file}")
    
    # Save predictions
    predictions_df = pd.DataFrame({
        'true_label': y_test,
        'predicted_label': preds,
        'probability': probs
    })
    
    predictions_file = args.output_dir / "test_predictions.csv"
    predictions_df.to_csv(predictions_file, index=False)
    print(f"  Predictions saved to: {predictions_file}")
    
    print("\n" + "=" * 80)
    print("EVALUATION COMPLETE")
    print("=" * 80)
    print(f"\nResults saved to: {args.output_dir}")

if __name__ == "__main__":
    main()


