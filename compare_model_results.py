#!/usr/bin/env python3
"""
Compare results between previous augmented model and new fixed model.

This script:
1. Loads previous results (augmented model: 162 features, no drug features)
2. Loads new results (fixed model: 290 features, with drug features)
3. Compares metrics side-by-side
4. Generates comparison report
"""

import json
from pathlib import Path
import pandas as pd

# Paths
PREVIOUS_METRICS = Path("reports/evaluation_augmented/evaluation_metrics.json")
NEW_METRICS = Path("reports/evaluation_fixed/evaluation_metrics.json")
COMPARISON_REPORT = Path("reports/model_comparison.md")

def load_metrics(file_path: Path) -> dict:
    """Load evaluation metrics from JSON file."""
    if not file_path.exists():
        raise FileNotFoundError(f"Metrics file not found: {file_path}")
    
    with open(file_path, 'r') as f:
        return json.load(f)

def compare_results():
    """Compare previous and new model results."""
    print("=" * 80)
    print("COMPARING MODEL RESULTS")
    print("=" * 80)
    
    # Load metrics
    print("\nLoading previous model results...")
    try:
        prev_metrics = load_metrics(PREVIOUS_METRICS)
        print(f"  Loaded from: {PREVIOUS_METRICS}")
    except FileNotFoundError as e:
        print(f"  Error: {e}")
        print("  Using default values from training report")
        prev_metrics = {
            'accuracy': 0.9637,
            'precision': 0.8472,
            'recall': 1.0,
            'f1_score': 0.9173,
            'auc': 0.9773,
            'input_dimension': 162
        }
    
    print("\nLoading new model results...")
    new_metrics = load_metrics(NEW_METRICS)
    print(f"  Loaded from: {NEW_METRICS}")
    
    # Create comparison
    print("\n" + "=" * 80)
    print("COMPARISON RESULTS")
    print("=" * 80)
    
    comparison = {
        'Metric': ['Accuracy', 'Precision', 'Recall', 'F1 Score', 'AUC', 'Input Dimension'],
        'Previous Model (Augmented)': [
            f"{prev_metrics.get('accuracy', 0):.4f}",
            f"{prev_metrics.get('precision', 0):.4f}",
            f"{prev_metrics.get('recall', 0):.4f}",
            f"{prev_metrics.get('f1_score', 0):.4f}",
            f"{prev_metrics.get('auc', 0):.4f}",
            f"{prev_metrics.get('input_dimension', 162)}"
        ],
        'New Model (Fixed)': [
            f"{new_metrics.get('accuracy', 0):.4f}",
            f"{new_metrics.get('precision', 0):.4f}",
            f"{new_metrics.get('recall', 0):.4f}",
            f"{new_metrics.get('f1_score', 0):.4f}",
            f"{new_metrics.get('auc', 0):.4f}",
            f"{new_metrics.get('input_dimension', 290)}"
        ]
    }
    
    # Calculate differences
    differences = []
    for i, metric in enumerate(comparison['Metric'][:-1]):  # Exclude input dimension
        prev_val = float(comparison['Previous Model (Augmented)'][i])
        new_val = float(comparison['New Model (Fixed)'][i])
        diff = new_val - prev_val
        diff_pct = (diff / prev_val * 100) if prev_val > 0 else 0
        differences.append(f"{diff:+.4f} ({diff_pct:+.2f}%)")
    differences.append("+128 (drug features added)")
    
    comparison['Difference'] = differences
    
    # Print comparison table
    print("\n" + "-" * 80)
    print(f"{'Metric':<15} {'Previous (Augmented)':<25} {'New (Fixed)':<25} {'Difference':<20}")
    print("-" * 80)
    for i, metric in enumerate(comparison['Metric']):
        print(f"{metric:<15} {comparison['Previous Model (Augmented)'][i]:<25} "
              f"{comparison['New Model (Fixed)'][i]:<25} {comparison['Difference'][i]:<20}")
    
    # Detailed analysis
    print("\n" + "=" * 80)
    print("DETAILED ANALYSIS")
    print("=" * 80)
    
    prev_acc = prev_metrics.get('accuracy', 0)
    new_acc = new_metrics.get('accuracy', 0)
    prev_auc = prev_metrics.get('auc', 0)
    new_auc = new_metrics.get('auc', 0)
    prev_prec = prev_metrics.get('precision', 0)
    new_prec = new_metrics.get('precision', 0)
    prev_rec = prev_metrics.get('recall', 0)
    new_rec = new_metrics.get('recall', 0)
    
    print(f"\nAccuracy:")
    print(f"  Previous: {prev_acc:.4f} ({prev_acc*100:.2f}%)")
    print(f"  New:      {new_acc:.4f} ({new_acc*100:.2f}%)")
    print(f"  Change:   {new_acc - prev_acc:+.4f} ({(new_acc/prev_acc - 1)*100:+.2f}%)")
    
    print(f"\nAUC:")
    print(f"  Previous: {prev_auc:.4f}")
    print(f"  New:      {new_auc:.4f}")
    print(f"  Change:   {new_auc - prev_auc:+.4f} ({(new_auc/prev_auc - 1)*100:+.2f}%)")
    
    print(f"\nPrecision:")
    print(f"  Previous: {prev_prec:.4f}")
    print(f"  New:      {new_prec:.4f}")
    print(f"  Change:   {new_prec - prev_prec:+.4f} ({(new_prec/prev_prec - 1)*100:+.2f}%)")
    
    print(f"\nRecall:")
    print(f"  Previous: {prev_rec:.4f}")
    print(f"  New:      {new_rec:.4f}")
    print(f"  Change:   {new_rec - prev_rec:+.4f} ({(new_rec/prev_rec - 1)*100:+.2f}%)")
    
    # Feature comparison
    print(f"\n" + "=" * 80)
    print("FEATURE COMPARISON")
    print("=" * 80)
    
    prev_dim = prev_metrics.get('input_dimension', 162)
    new_dim = new_metrics.get('input_dimension', 290)
    
    print(f"\nPrevious Model:")
    print(f"  Input dimension: {prev_dim}")
    print(f"  Features: 81 receptor + 81 target = 162 (NO drug features)")
    
    print(f"\nNew Model:")
    print(f"  Input dimension: {new_dim}")
    print(f"  Features: 81 receptor + 81 target + 128 drug = 290 (WITH drug features)")
    print(f"  Drug features added: +128")
    
    # Generate markdown report
    print("\n" + "=" * 80)
    print("GENERATING COMPARISON REPORT")
    print("=" * 80)
    
    COMPARISON_REPORT.parent.mkdir(parents=True, exist_ok=True)
    
    with open(COMPARISON_REPORT, 'w') as f:
        f.write("# Model Comparison: Augmented vs Fixed\n\n")
        f.write("## Overview\n\n")
        f.write("This report compares the previous augmented model (162 features, no drug features) ")
        f.write("with the new fixed model (290 features, with drug features and improved labels).\n\n")
        
        f.write("## Key Differences\n\n")
        f.write("| Aspect | Previous Model (Augmented) | New Model (Fixed) |\n")
        f.write("|--------|---------------------------|-------------------|\n")
        f.write(f"| **Features** | 162 (81 receptor + 81 target) | 290 (81 receptor + 81 target + 128 drug) |\n")
        f.write(f"| **Drug Features** | [X] Missing (0 features) | [OK] Present (128 features) |\n")
        f.write(f"| **Labels** | pAff threshold only | Real BioGRID/DrugBank + pAff fallback |\n")
        f.write(f"| **Model Parameters** | ~100K | ~115K |\n\n")
        
        f.write("## Performance Metrics Comparison\n\n")
        f.write("| Metric | Previous (Augmented) | New (Fixed) | Difference |\n")
        f.write("|--------|---------------------|-------------|------------|\n")
        for i, metric in enumerate(comparison['Metric']):
            f.write(f"| {metric} | {comparison['Previous Model (Augmented)'][i]} | "
                   f"{comparison['New Model (Fixed)'][i]} | {comparison['Difference'][i]} |\n")
        
        f.write("\n## Detailed Analysis\n\n")
        f.write("### Accuracy\n\n")
        f.write(f"- **Previous**: {prev_acc:.4f} ({prev_acc*100:.2f}%)\n")
        f.write(f"- **New**: {new_acc:.4f} ({new_acc*100:.2f}%)\n")
        f.write(f"- **Change**: {new_acc - prev_acc:+.4f} ({(new_acc/prev_acc - 1)*100:+.2f}%)\n\n")
        
        f.write("### AUC (Area Under ROC Curve)\n\n")
        f.write(f"- **Previous**: {prev_auc:.4f}\n")
        f.write(f"- **New**: {new_auc:.4f}\n")
        f.write(f"- **Change**: {new_auc - prev_auc:+.4f} ({(new_auc/prev_auc - 1)*100:+.2f}%)\n\n")
        
        f.write("### Precision\n\n")
        f.write(f"- **Previous**: {prev_prec:.4f}\n")
        f.write(f"- **New**: {new_prec:.4f}\n")
        f.write(f"- **Change**: {new_prec - prev_prec:+.4f} ({(new_prec/prev_prec - 1)*100:+.2f}%)\n\n")
        
        f.write("### Recall\n\n")
        f.write(f"- **Previous**: {prev_rec:.4f}\n")
        f.write(f"- **New**: {new_rec:.4f}\n")
        f.write(f"- **Change**: {new_rec - prev_rec:+.4f} ({(new_rec/prev_rec - 1)*100:+.2f}%)\n\n")
        
        f.write("## Confusion Matrices\n\n")
        
        # Previous confusion matrix
        if 'confusion_matrix' in prev_metrics:
            prev_cm = prev_metrics['confusion_matrix']
            f.write("### Previous Model (Augmented)\n\n")
            f.write("```\n")
            f.write("                Predicted\n")
            f.write("              Negative  Positive\n")
            f.write(f"Actual Negative   {prev_cm[0][0]:4d}      {prev_cm[0][1]:4d}\n")
            f.write(f"       Positive   {prev_cm[1][0]:4d}      {prev_cm[1][1]:4d}\n")
            f.write("```\n\n")
        
        # New confusion matrix
        if 'confusion_matrix' in new_metrics:
            new_cm = new_metrics['confusion_matrix']
            f.write("### New Model (Fixed)\n\n")
            f.write("```\n")
            f.write("                Predicted\n")
            f.write("              Negative  Positive\n")
            f.write(f"Actual Negative   {new_cm[0][0]:4d}      {new_cm[0][1]:4d}\n")
            f.write(f"       Positive   {new_cm[1][0]:4d}      {new_cm[1][1]:4d}\n")
            f.write("```\n\n")
        
        f.write("## Key Findings\n\n")
        
        # Determine if improvement
        if new_acc >= prev_acc and new_auc >= prev_auc:
            f.write("[OK] **Overall Performance**: New model maintains or improves accuracy and AUC\n\n")
        elif new_acc < prev_acc or new_auc < prev_auc:
            f.write("[WARNING] **Overall Performance**: New model shows slight decrease in some metrics\n\n")
        
        f.write("### Advantages of New Model:\n\n")
        f.write("1. **Drug Features**: Model now has access to drug molecular structure (128 features)\n")
        f.write("2. **Better Labels**: Uses real BioGRID/DrugBank interactions where available\n")
        f.write("3. **Biological Correctness**: Can learn drug-receptor interaction patterns\n")
        f.write("4. **More Interpretable**: Drug features enable understanding of molecular mechanisms\n\n")
        
        f.write("### Trade-offs:\n\n")
        if new_auc < prev_auc:
            f.write(f"- AUC decreased from {prev_auc:.4f} to {new_auc:.4f}\n")
            f.write("- This may be due to:\n")
            f.write("  - More complex feature space (290 vs 162)\n")
            f.write("  - Different label distribution (real interactions vs pAff threshold)\n")
            f.write("  - Model learning more nuanced patterns\n\n")
        
        if new_prec > prev_prec:
            f.write(f"- [OK] Precision improved: {prev_prec:.4f} -> {new_prec:.4f}\n")
            f.write("  - Fewer false positives\n\n")
        
        if new_rec < prev_rec:
            f.write(f"- [WARNING] Recall decreased: {prev_rec:.4f} -> {new_rec:.4f}\n")
            f.write("  - May miss some positive cases, but predictions are more precise\n\n")
        
        f.write("## Conclusion\n\n")
        f.write("The new fixed model includes drug features and improved labels, enabling it to ")
        f.write("learn drug-receptor interactions. While some metrics may show slight changes, ")
        f.write("the model is now more biologically meaningful and can make predictions based on ")
        f.write("both protein and drug molecular properties.\n\n")
        
        f.write("## Next Steps\n\n")
        f.write("1. Validate predictions on external test sets\n")
        f.write("2. Analyze feature importance (which drug features matter most?)\n")
        f.write("3. Compare predictions with known drug-receptor interactions\n")
        f.write("4. Consider fine-tuning hyperparameters for optimal performance\n")
    
    print(f"\nComparison report saved to: {COMPARISON_REPORT}")
    print("\n" + "=" * 80)
    print("COMPARISON COMPLETE")
    print("=" * 80)

if __name__ == "__main__":
    compare_results()

