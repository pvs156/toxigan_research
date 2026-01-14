"""
Evaluation script for multi-view HormoNet model.
"""
from __future__ import annotations
import numpy as np
import torch
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, roc_auc_score, confusion_matrix
)
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

from .model_multiview import HormoNetMultiView
from ..io.file_paths import PROCESSED, MODELS, REPORTS

X_TEST_MV = PROCESSED / "X_test_multiview.npy"
Y_TEST_MV = PROCESSED / "y_test_multiview.npy"
HORMONET_MV_MODEL = MODELS / "hormonet_multiview.pt"
TRAINING_METRICS_MV = REPORTS / "training_metrics_multiview.md"
CONFUSION_MATRIX_MV = REPORTS / "confusion_matrix_multiview.png"

def load_test_data():
    """Load test data."""
    X_test = np.load(X_TEST_MV)
    y_test = np.load(Y_TEST_MV)
    return X_test, y_test

def evaluate():
    """Evaluate the trained multi-view model on test set."""
    print("Loading test data...")
    X_test, y_test = load_test_data()
    print(f"Test set: {X_test.shape}")
    
    # Load model
    print("\nLoading trained model...")
    input_dim = X_test.shape[1]
    model = HormoNetMultiView(input_dim=input_dim, hidden_dims=[256, 128, 64])
    model.load_state_dict(torch.load(HORMONET_MV_MODEL))
    model.eval()
    print(f"Model loaded: {model.get_num_params():,} parameters")
    
    # Make predictions
    print("\nMaking predictions...")
    with torch.no_grad():
        X_tensor = torch.FloatTensor(X_test)
        y_pred_proba = model(X_tensor).numpy().flatten()
        y_pred = (y_pred_proba > 0.5).astype(int)
    
    # Calculate metrics
    print("\nCalculating metrics...")
    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred, zero_division=0)
    recall = recall_score(y_test, y_pred, zero_division=0)
    f1 = f1_score(y_test, y_pred, zero_division=0)
    auc = roc_auc_score(y_test, y_pred_proba)
    
    print("\n=== Test Set Metrics (Multi-View) ===")
    print(f"Accuracy:  {accuracy:.4f}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall:    {recall:.4f}")
    print(f"F1 Score:  {f1:.4f}")
    print(f"AUC:       {auc:.4f}")
    
    # Confusion matrix
    cm = confusion_matrix(y_test, y_pred)
    print("\nConfusion Matrix:")
    print(cm)
    
    # Plot confusion matrix
    print("\nGenerating confusion matrix plot...")
    plt.figure(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                xticklabels=['Negative', 'Positive'],
                yticklabels=['Negative', 'Positive'])
    plt.title('Confusion Matrix - HormoNet Multi-View\n(Test Set)')
    plt.ylabel('True Label')
    plt.xlabel('Predicted Label')
    plt.tight_layout()
    plt.savefig(CONFUSION_MATRIX_MV, dpi=150)
    print(f"Saved confusion matrix to: {CONFUSION_MATRIX_MV}")
    plt.close()
    
    # Append metrics to training report
    print("\nUpdating training metrics report...")
    with open(TRAINING_METRICS_MV, 'a') as f:
        f.write("\n## Test Set Evaluation\n\n")
        f.write(f"- Test samples: {len(y_test)}\n")
        f.write(f"- Accuracy: {accuracy:.4f}\n")
        f.write(f"- Precision: {precision:.4f}\n")
        f.write(f"- Recall: {recall:.4f}\n")
        f.write(f"- F1 Score: {f1:.4f}\n")
        f.write(f"- AUC: {auc:.4f}\n\n")
        
        f.write("### Confusion Matrix\n\n")
        f.write("```\n")
        f.write(f"                Predicted\n")
        f.write(f"              Neg    Pos\n")
        f.write(f"True  Neg    {cm[0,0]:4d}   {cm[0,1]:4d}\n")
        f.write(f"      Pos    {cm[1,0]:4d}   {cm[1,1]:4d}\n")
        f.write("```\n\n")
        
        f.write(f"Confusion matrix plot: `{CONFUSION_MATRIX_MV.name}`\n")
        
        f.write("\n## Model Comparison\n\n")
        f.write("Compare with baseline protein-only model:\n")
        f.write("- Baseline input: 102 features (protein only)\n")
        f.write("- Multi-view input: 230 features (protein + drug)\n")
        f.write("- Expected improvement with real labels\n")
    
    print(f"Updated: {TRAINING_METRICS_MV}")
    print("\n[OK] Multi-view evaluation complete!")
    
    metrics = {
        'accuracy': accuracy,
        'precision': precision,
        'recall': recall,
        'f1': f1,
        'auc': auc,
        'confusion_matrix': cm
    }
    
    return metrics

if __name__ == "__main__":
    metrics = evaluate()




















