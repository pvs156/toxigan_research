#!/usr/bin/env python3
"""
Stage 6: Model Evaluation & Performance Metrics

Evaluate the trained model on held-out test set and generate comprehensive metrics.
"""
import os
import sys
import json
import time
import argparse
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any

import pandas as pd
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from scipy.stats import spearmanr, pearsonr
from tqdm import tqdm
import matplotlib.pyplot as plt
import seaborn as sns

# Add src to path
sys.path.append(str(Path(__file__).parent))
from config import *
from utils_common import *
from simple_model import SimpleBindingModel, create_simple_model
from run_training import ImprovedBindingModel
from run_step3 import BindingAffinityDataset

def collate_evaluation_batch(batch):
    """Custom collate function for evaluation batches."""
    from torch_geometric.data import Batch
    
    ligand_graphs = [item['ligand_graph'] for item in batch]
    protein_vectors = torch.stack([item['protein_vector'] for item in batch])
    pAff_values = torch.stack([item['pAff'] for item in batch])
    
    # Batch the graphs
    ligand_batch = Batch.from_data_list(ligand_graphs)
    
    return {
        'ligand_batch': ligand_batch,
        'protein_vectors': protein_vectors,
        'pAff': pAff_values
    }

def evaluate_model(model: nn.Module, dataloader: DataLoader, device: str, 
                  logger) -> Tuple[np.ndarray, np.ndarray]:
    """Evaluate model and return predictions and targets."""
    
    model.eval()
    all_predictions = []
    all_targets = []
    
    logger.info(f"Evaluating model on {len(dataloader)} batches...")
    
    with torch.no_grad():
        for batch in tqdm(dataloader, desc="Evaluation"):
            # Move to device
            ligand_batch = batch['ligand_batch'].to(device)
            protein_vectors = batch['protein_vectors'].to(device)
            targets = batch['pAff'].to(device)
            
            # Forward pass
            predictions = model(ligand_batch, protein_vectors)
            
            # Collect results
            all_predictions.extend(predictions.cpu().numpy())
            all_targets.extend(targets.cpu().numpy())
    
    predictions_array = np.array(all_predictions)
    targets_array = np.array(all_targets)
    
    logger.info(f"Collected {len(predictions_array)} predictions")
    
    return predictions_array, targets_array

def compute_comprehensive_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """Compute comprehensive evaluation metrics."""
    
    # Basic regression metrics
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    mae = mean_absolute_error(y_true, y_pred)
    r2 = r2_score(y_true, y_pred)
    
    # Correlation metrics
    pearson_r, pearson_p = pearsonr(y_true, y_pred)
    spearman_r, spearman_p = spearmanr(y_true, y_pred)
    
    # Additional metrics
    mse = mean_squared_error(y_true, y_pred)
    
    # Residual statistics
    residuals = y_pred - y_true
    mean_residual = np.mean(residuals)
    std_residual = np.std(residuals)
    
    # Percentage within thresholds
    within_0_5 = np.mean(np.abs(residuals) <= 0.5) * 100
    within_1_0 = np.mean(np.abs(residuals) <= 1.0) * 100
    within_2_0 = np.mean(np.abs(residuals) <= 2.0) * 100
    
    metrics = {
        "RMSE": float(rmse),
        "MAE": float(mae),
        "MSE": float(mse),
        "R2": float(r2),
        "Pearson_R": float(pearson_r),
        "Pearson_p": float(pearson_p),
        "Spearman_R": float(spearman_r),
        "Spearman_p": float(spearman_p),
        "Mean_Residual": float(mean_residual),
        "Std_Residual": float(std_residual),
        "Within_0.5_pAff": float(within_0_5),
        "Within_1.0_pAff": float(within_1_0),
        "Within_2.0_pAff": float(within_2_0),
        "NumSamples": int(len(y_true)),
        "Target_Mean": float(np.mean(y_true)),
        "Target_Std": float(np.std(y_true)),
        "Pred_Mean": float(np.mean(y_pred)),
        "Pred_Std": float(np.std(y_pred))
    }
    
    return metrics

def create_evaluation_plots(y_true: np.ndarray, y_pred: np.ndarray, 
                          metrics: Dict[str, float], output_dir: Path):
    """Create comprehensive evaluation plots."""
    
    # Set style
    plt.style.use('default')
    sns.set_palette("husl")
    
    # 1. Prediction Scatter Plot
    fig, ax = plt.subplots(1, 1, figsize=(8, 8))
    
    # Scatter plot
    ax.scatter(y_true, y_pred, alpha=0.6, s=50, edgecolors='black', linewidth=0.5)
    
    # Perfect prediction line
    min_val = min(np.min(y_true), np.min(y_pred))
    max_val = max(np.max(y_true), np.max(y_pred))
    ax.plot([min_val, max_val], [min_val, max_val], 'r--', linewidth=2, label='Perfect Prediction')
    
    # Regression line
    z = np.polyfit(y_true, y_pred, 1)
    p = np.poly1d(z)
    ax.plot(y_true, p(y_true), 'b-', linewidth=2, alpha=0.8, label=f'Fit: y = {z[0]:.2f}x + {z[1]:.2f}')
    
    ax.set_xlabel('True pAff', fontsize=12)
    ax.set_ylabel('Predicted pAff', fontsize=12)
    ax.set_title(f'Prediction Scatter Plot\nR² = {metrics["R2"]:.3f}, RMSE = {metrics["RMSE"]:.3f}', fontsize=14)
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    # Add metrics text
    textstr = f'Pearson R: {metrics["Pearson_R"]:.3f}\nSpearman R: {metrics["Spearman_R"]:.3f}\nMAE: {metrics["MAE"]:.3f}'
    props = dict(boxstyle='round', facecolor='wheat', alpha=0.8)
    ax.text(0.05, 0.95, textstr, transform=ax.transAxes, fontsize=10,
            verticalalignment='top', bbox=props)
    
    plt.tight_layout()
    plt.savefig(output_dir / 'prediction_scatter.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 2. Residual Plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
    
    # Residuals vs Predicted
    residuals = y_pred - y_true
    ax1.scatter(y_pred, residuals, alpha=0.6, s=50, edgecolors='black', linewidth=0.5)
    ax1.axhline(y=0, color='r', linestyle='--', linewidth=2)
    ax1.set_xlabel('Predicted pAff', fontsize=12)
    ax1.set_ylabel('Residuals (Pred - True)', fontsize=12)
    ax1.set_title('Residuals vs Predicted Values', fontsize=14)
    ax1.grid(True, alpha=0.3)
    
    # Residual histogram
    ax2.hist(residuals, bins=20, alpha=0.7, edgecolor='black', density=True)
    ax2.axvline(x=0, color='r', linestyle='--', linewidth=2)
    ax2.set_xlabel('Residuals (Pred - True)', fontsize=12)
    ax2.set_ylabel('Density', fontsize=12)
    ax2.set_title(f'Residual Distribution\nMean: {np.mean(residuals):.3f}, Std: {np.std(residuals):.3f}', fontsize=14)
    ax2.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_dir / 'residual_analysis.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 3. Ranking Correlation Plot
    fig, ax = plt.subplots(1, 1, figsize=(8, 8))
    
    # Sort by true values for ranking visualization
    sorted_indices = np.argsort(y_true)
    true_ranks = np.arange(len(y_true))
    pred_ranks = np.argsort(np.argsort(y_pred[sorted_indices]))
    
    ax.scatter(true_ranks, pred_ranks, alpha=0.6, s=50, edgecolors='black', linewidth=0.5)
    ax.plot([0, len(y_true)-1], [0, len(y_true)-1], 'r--', linewidth=2, label='Perfect Ranking')
    
    ax.set_xlabel('True Ranking', fontsize=12)
    ax.set_ylabel('Predicted Ranking', fontsize=12)
    ax.set_title(f'Ranking Correlation\nSpearman R = {metrics["Spearman_R"]:.3f}', fontsize=14)
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_dir / 'ranking_correlation.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 4. Error Distribution Plot
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 12))
    
    # Absolute error vs true values
    abs_errors = np.abs(residuals)
    ax1.scatter(y_true, abs_errors, alpha=0.6, s=50, edgecolors='black', linewidth=0.5)
    ax1.set_xlabel('True pAff', fontsize=12)
    ax1.set_ylabel('Absolute Error', fontsize=12)
    ax1.set_title('Absolute Error vs True Values', fontsize=14)
    ax1.grid(True, alpha=0.3)
    
    # Absolute error vs predicted values
    ax2.scatter(y_pred, abs_errors, alpha=0.6, s=50, edgecolors='black', linewidth=0.5)
    ax2.set_xlabel('Predicted pAff', fontsize=12)
    ax2.set_ylabel('Absolute Error', fontsize=12)
    ax2.set_title('Absolute Error vs Predicted Values', fontsize=14)
    ax2.grid(True, alpha=0.3)
    
    # Error thresholds
    thresholds = [0.5, 1.0, 1.5, 2.0, 2.5]
    percentages = [np.mean(abs_errors <= t) * 100 for t in thresholds]
    
    ax3.bar(range(len(thresholds)), percentages, alpha=0.7, edgecolor='black')
    ax3.set_xlabel('Error Threshold (pAff units)', fontsize=12)
    ax3.set_ylabel('Percentage of Predictions (%)', fontsize=12)
    ax3.set_title('Prediction Accuracy by Error Threshold', fontsize=14)
    ax3.set_xticks(range(len(thresholds)))
    ax3.set_xticklabels([f'≤{t}' for t in thresholds])
    ax3.grid(True, alpha=0.3, axis='y')
    
    # Add percentage labels on bars
    for i, v in enumerate(percentages):
        ax3.text(i, v + 1, f'{v:.1f}%', ha='center', va='bottom')
    
    # Q-Q plot for residuals
    from scipy import stats
    stats.probplot(residuals, dist="norm", plot=ax4)
    ax4.set_title('Q-Q Plot: Residuals vs Normal Distribution', fontsize=14)
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_dir / 'error_analysis.png', dpi=300, bbox_inches='tight')
    plt.close()

def print_metrics_table(metrics: Dict[str, float], logger):
    """Print formatted metrics table."""
    
    logger.info("=" * 50)
    logger.info("MODEL EVALUATION RESULTS")
    logger.info("=" * 50)
    
    # Main metrics
    main_metrics = [
        ("RMSE", "RMSE", ".3f"),
        ("MAE", "MAE", ".3f"),
        ("R²", "R2", ".3f"),
        ("Spearman R", "Spearman_R", ".3f"),
        ("Pearson R", "Pearson_R", ".3f")
    ]
    
    logger.info(f"{'Metric':<15} {'Value':<10}")
    logger.info("-" * 25)
    for display_name, key, fmt in main_metrics:
        value = metrics[key]
        logger.info(f"{display_name:<15} {value:{fmt}}")
    
    logger.info("")
    logger.info("Additional Statistics:")
    logger.info(f"{'Samples':<20} {metrics['NumSamples']:>10d}")
    logger.info(f"{'Mean Residual':<20} {metrics['Mean_Residual']:>10.3f}")
    logger.info(f"{'Std Residual':<20} {metrics['Std_Residual']:>10.3f}")
    
    logger.info("")
    logger.info("Prediction Accuracy:")
    logger.info(f"{'Within ±0.5 pAff':<20} {metrics['Within_0.5_pAff']:>9.1f}%")
    logger.info(f"{'Within ±1.0 pAff':<20} {metrics['Within_1.0_pAff']:>9.1f}%")
    logger.info(f"{'Within ±2.0 pAff':<20} {metrics['Within_2.0_pAff']:>9.1f}%")
    
    logger.info("")
    logger.info("Data Statistics:")
    logger.info(f"{'True pAff Range':<20} {metrics['Target_Mean'] - metrics['Target_Std']:.2f} - {metrics['Target_Mean'] + metrics['Target_Std']:.2f}")
    logger.info(f"{'Pred pAff Range':<20} {metrics['Pred_Mean'] - metrics['Pred_Std']:.2f} - {metrics['Pred_Mean'] + metrics['Pred_Std']:.2f}")
    
    logger.info("=" * 50)

def main():
    parser = argparse.ArgumentParser(description="Stage 6: Model Evaluation")
    parser.add_argument("--model-path", type=Path, 
                       default=Path("outputs/model_step/best_model.pt"),
                       help="Path to trained model checkpoint")
    parser.add_argument("--dataset-dir", type=Path, default=DATASET_OUTPUT_DIR,
                       help="Dataset directory with split indices")
    parser.add_argument("--protein-dir", type=Path, default=PROTEIN_OUTPUT_DIR,
                       help="Protein features directory")
    parser.add_argument("--ligand-dir", type=Path, default=LIGAND_OUTPUT_DIR,
                       help="Ligand features directory")
    parser.add_argument("--output-dir", type=Path, default=Path("outputs/evaluation"),
                       help="Output directory for evaluation results")
    parser.add_argument("--batch-size", type=int, default=16,
                       help="Batch size for evaluation")
    parser.add_argument("--device", type=str, default="auto",
                       help="Device for evaluation")
    parser.add_argument("--plot", action="store_true", default=True,
                       help="Generate evaluation plots")
    parser.add_argument("--seed", type=int, default=RANDOM_SEED,
                       help="Random seed")
    
    args = parser.parse_args()
    
    # Set random seed
    set_random_seeds()
    
    # Setup device
    if args.device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    else:
        device = args.device
    
    # Create output directory
    args.output_dir.mkdir(parents=True, exist_ok=True)
    
    # Setup logging
    log_file = args.output_dir / "run_log.txt"
    logger = setup_logging(log_file)
    
    start_time = time.time()
    
    logger.info("=== Stage 6: Model Evaluation ===")
    logger.info(f"Model path: {args.model_path}")
    logger.info(f"Dataset directory: {args.dataset_dir}")
    logger.info(f"Output directory: {args.output_dir}")
    logger.info(f"Batch size: {args.batch_size}")
    logger.info(f"Device: {device}")
    logger.info(f"Generate plots: {args.plot}")
    
    try:
        # Load dataset components
        logger.info("Loading dataset components...")
        
        samples_df = pd.read_parquet(args.dataset_dir / "samples.parquet")
        split_assignments = pd.read_parquet(args.dataset_dir / "split_assignments.parquet")
        protein_manifest = pd.read_parquet(args.protein_dir / "protein_manifest.parquet")
        ligand_manifest = pd.read_parquet(args.ligand_dir / "ligand_manifest.parquet")
        
        logger.info(f"Loaded {len(samples_df)} total samples")
        
        # Get test indices
        test_indices = split_assignments[split_assignments['split'] == 'test'].index.tolist()
        
        if len(test_indices) == 0:
            logger.warning("No test samples found! Using a subset of training data for demonstration.")
            # Use last 20% of data as test set
            n_samples = len(samples_df)
            test_indices = list(range(int(0.8 * n_samples), n_samples))
        
        logger.info(f"Evaluating on {len(test_indices)} test samples")
        
        # Create test dataset
        test_samples = samples_df.iloc[test_indices]
        
        test_dataset = BindingAffinityDataset(test_samples, protein_manifest, ligand_manifest)
        
        # Create data loader
        test_loader = DataLoader(
            test_dataset,
            batch_size=args.batch_size,
            shuffle=False,
            collate_fn=collate_evaluation_batch,
            num_workers=0
        )
        
        logger.info(f"Created test loader with {len(test_loader)} batches")
        
        # Load trained model
        logger.info(f"Loading trained model from {args.model_path}")
        
        if not args.model_path.exists():
            raise FileNotFoundError(f"Model file not found: {args.model_path}")
        
        # Load checkpoint to determine model type
        checkpoint = torch.load(args.model_path, map_location=device, weights_only=False)
        
        # Create appropriate model architecture
        if 'config' in checkpoint and checkpoint['config'].get('model_type') == 'ImprovedBindingModel':
            logger.info("Loading ImprovedBindingModel")
            model = ImprovedBindingModel(
                protein_dim=ESM2_EMBEDDING_DIM,
                ligand_hidden=64,
                protein_hidden=128,
                fusion_hidden=128,
                dropout=0.2
            ).to(device)
        else:
            logger.info("Loading SimpleBindingModel")
            model = create_simple_model(protein_dim=ESM2_EMBEDDING_DIM, device=device)
        
        # Load weights
        if 'model_state_dict' in checkpoint:
            model.load_state_dict(checkpoint['model_state_dict'])
            logger.info("Loaded model state dict from checkpoint")
        else:
            model.load_state_dict(checkpoint)
            logger.info("Loaded model weights directly")
        
        model.eval()
        logger.info("Model loaded and set to evaluation mode")
        
        # Run evaluation
        y_pred, y_true = evaluate_model(model, test_loader, device, logger)
        
        # Compute metrics
        logger.info("Computing evaluation metrics...")
        metrics = compute_comprehensive_metrics(y_true, y_pred)
        
        # Save metrics
        metrics_file = args.output_dir / "metrics.json"
        with open(metrics_file, 'w') as f:
            json.dump(metrics, f, indent=2)
        logger.info(f"Saved metrics to {metrics_file}")
        
        # Print results
        print_metrics_table(metrics, logger)
        
        # Generate plots
        if args.plot:
            logger.info("Generating evaluation plots...")
            create_evaluation_plots(y_true, y_pred, metrics, args.output_dir)
            logger.info("Plots saved to output directory")
        
        # Save predictions for further analysis
        predictions_df = pd.DataFrame({
            'true_pAff': y_true,
            'pred_pAff': y_pred,
            'residual': y_pred - y_true,
            'abs_error': np.abs(y_pred - y_true)
        })
        
        predictions_file = args.output_dir / "predictions.csv"
        predictions_df.to_csv(predictions_file, index=False)
        logger.info(f"Saved detailed predictions to {predictions_file}")
        
        # Runtime summary
        end_time = time.time()
        runtime = end_time - start_time
        
        logger.info("=== Evaluation Complete ===")
        logger.info(f"Runtime: {runtime:.2f} seconds")
        logger.info(f"Results saved to: {args.output_dir}")
        
    except Exception as e:
        logger.error(f"Evaluation failed: {e}")
        raise

if __name__ == "__main__":
    main()
