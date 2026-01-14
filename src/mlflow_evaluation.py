#!/usr/bin/env python3
"""
Model Evaluation with MLflow Integration
"""

import sys
import argparse
import torch
import torch.nn as nn
import pandas as pd
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from scipy.stats import spearmanr, pearsonr
import json
import logging
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Add src to path for imports
sys.path.append(str(Path(__file__).parent))

try:
    from .config import *
    from .utils_common import *
    from .simple_model import *
    from .mlflow_config import *
    from .run_training_mlflow import ImprovedBindingModel, compute_metrics
except ImportError:
    from config import *
    from utils_common import *
    from simple_model import *
    from mlflow_config import *
    from run_training_mlflow import ImprovedBindingModel, compute_metrics

import mlflow
import mlflow.pytorch

def create_evaluation_plots(y_true: np.ndarray, y_pred: np.ndarray, save_dir: Path) -> dict:
    """Create comprehensive evaluation plots."""
    
    plots = {}
    
    # Set style
    plt.style.use('default')
    sns.set_palette("husl")
    
    # 1. Prediction scatter plot
    plt.figure(figsize=(10, 8))
    
    # Main scatter plot
    plt.subplot(2, 2, 1)
    plt.scatter(y_true, y_pred, alpha=0.6, s=30)
    
    # Perfect prediction line
    min_val = min(y_true.min(), y_pred.min())
    max_val = max(y_true.max(), y_pred.max())
    plt.plot([min_val, max_val], [min_val, max_val], 'r--', alpha=0.8, linewidth=2)
    
    # Regression line
    z = np.polyfit(y_true, y_pred, 1)
    p = np.poly1d(z)
    plt.plot(y_true, p(y_true), "b-", alpha=0.8, linewidth=2)
    
    plt.xlabel('True pAff')
    plt.ylabel('Predicted pAff')
    plt.title('Predicted vs True Binding Affinity')
    plt.grid(True, alpha=0.3)
    
    # Add metrics text
    r2 = r2_score(y_true, y_pred)
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    mae = mean_absolute_error(y_true, y_pred)
    spearman_r, _ = spearmanr(y_true, y_pred)
    
    textstr = f'R² = {r2:.3f}\nRMSE = {rmse:.3f}\nMAE = {mae:.3f}\nSpearman = {spearman_r:.3f}'
    plt.text(0.05, 0.95, textstr, transform=plt.gca().transAxes, fontsize=10,
             verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    # 2. Residual plot
    plt.subplot(2, 2, 2)
    residuals = y_pred - y_true
    plt.scatter(y_pred, residuals, alpha=0.6, s=30)
    plt.axhline(y=0, color='r', linestyle='--', alpha=0.8)
    plt.xlabel('Predicted pAff')
    plt.ylabel('Residuals')
    plt.title('Residual Plot')
    plt.grid(True, alpha=0.3)
    
    # 3. Distribution comparison
    plt.subplot(2, 2, 3)
    plt.hist(y_true, bins=30, alpha=0.7, label='True', density=True)
    plt.hist(y_pred, bins=30, alpha=0.7, label='Predicted', density=True)
    plt.xlabel('pAff')
    plt.ylabel('Density')
    plt.title('Distribution Comparison')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # 4. Error distribution
    plt.subplot(2, 2, 4)
    plt.hist(residuals, bins=30, alpha=0.7, edgecolor='black')
    plt.xlabel('Prediction Error')
    plt.ylabel('Frequency')
    plt.title('Error Distribution')
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    # Save plot
    plot_path = save_dir / 'evaluation_plots.png'
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    plots['evaluation_plots'] = plot_path
    
    # 5. Correlation heatmap (if multiple metrics)
    plt.figure(figsize=(8, 6))
    
    # Create correlation matrix
    data_df = pd.DataFrame({
        'True_pAff': y_true,
        'Predicted_pAff': y_pred,
        'Residuals': residuals,
        'Absolute_Error': np.abs(residuals)
    })
    
    corr_matrix = data_df.corr()
    
    # Plot heatmap
    sns.heatmap(corr_matrix, annot=True, cmap='coolwarm', center=0,
                square=True, linewidths=0.5, cbar_kws={"shrink": .5})
    plt.title('Correlation Matrix')
    plt.tight_layout()
    
    # Save correlation plot
    corr_path = save_dir / 'correlation_matrix.png'
    plt.savefig(corr_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    plots['correlation_matrix'] = corr_path
    
    return plots

def evaluate_model_with_mlflow(model_path: str, test_data_path: str, 
                              protein_manifest_path: str, ligand_manifest_path: str,
                              output_dir: str, experiment_name: str = "ToxiGAN_Evaluation"):
    """Evaluate model with comprehensive MLflow logging."""
    
    # Setup
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)
    
    # Start MLflow run
    run_name = f"evaluation_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    with MLflowRun(run_name, experiment_name) as tracker:
        
        # Log evaluation configuration
        config = create_experiment_config(
            stage="evaluation",
            model_path=model_path,
            test_data_path=test_data_path,
            device=str(device)
        )
        
        log_hyperparameters(config)
        log_code_version()
        
        logger.info(f"Starting model evaluation with MLflow tracking")
        logger.info(f"Model: {model_path}")
        logger.info(f"Device: {device}")
        
        # Load model
        logger.info("Loading trained model...")
        checkpoint = torch.load(model_path, map_location=device, weights_only=False)
        
        # Determine model type and create appropriate model
        if 'config' in checkpoint and checkpoint['config'].get('model_config', {}).get('architecture') == 'ImprovedBindingModel':
            logger.info("Loading ImprovedBindingModel")
            model_config = checkpoint['config']['model_config']
            model = ImprovedBindingModel(
                protein_dim=model_config.get('protein_dim', ESM2_EMBEDDING_DIM),
                ligand_hidden=model_config.get('ligand_hidden', 64),
                protein_hidden=model_config.get('protein_hidden', 128),
                fusion_hidden=model_config.get('fusion_hidden', 128),
                dropout=model_config.get('dropout', 0.2)
            ).to(device)
        else:
            logger.info("Loading SimpleBindingModel")
            model = create_simple_model(protein_dim=ESM2_EMBEDDING_DIM, device=device)
        
        # Load model weights
        if 'model_state_dict' in checkpoint:
            model.load_state_dict(checkpoint['model_state_dict'])
            logger.info("Loaded model state dict from checkpoint")
        else:
            model.load_state_dict(checkpoint)
            logger.info("Loaded model weights directly")
        
        model.eval()
        
        # Log model info
        total_params = sum(p.numel() for p in model.parameters())
        mlflow.log_param("model_total_parameters", total_params)
        
        # Load test dataset
        logger.info("Loading test dataset...")
        from run_step3 import BindingAffinityDataset, BindingDataLoader
        
        protein_manifest = pd.read_parquet(protein_manifest_path)
        ligand_manifest = pd.read_parquet(ligand_manifest_path)
        test_indices = pd.read_parquet(test_data_path)['row_index'].values
        samples_df = pd.read_parquet(Path(test_data_path).parent / 'samples.parquet')
        
        test_dataset = BindingAffinityDataset(samples_df.iloc[test_indices], protein_manifest, ligand_manifest)
        test_loader = BindingDataLoader(test_dataset, batch_size=32, shuffle=False).get_dataloader()
        
        # Log dataset info
        mlflow.log_param("test_size", len(test_dataset))
        log_dataset_info(test_data_path, "test")
        
        # Run evaluation
        logger.info("Running model evaluation...")
        all_predictions = []
        all_targets = []
        all_metadata = []
        
        with torch.no_grad():
            for batch in test_loader:
                # Move data to device
                ligand_graphs = batch['ligand_graph'].to(device)
                protein_vectors = batch['protein_vector'].to(device)
                targets = batch['pAff'].to(device)
                
                # Forward pass
                predictions = model(ligand_graphs, protein_vectors)
                
                # Store results
                all_predictions.extend(predictions.cpu().numpy())
                all_targets.extend(targets.cpu().numpy())
                
                # Store metadata if available
                if 'protein_seq_hash' in batch:
                    for i in range(len(predictions)):
                        all_metadata.append({
                            'protein_seq_hash': batch['protein_seq_hash'][i],
                            'ligand_smiles_hash': batch['ligand_smiles_hash'][i],
                            'true_pAff': targets[i].item(),
                            'pred_pAff': predictions[i].item()
                        })
        
        # Convert to numpy arrays
        y_true = np.array(all_targets)
        y_pred = np.array(all_predictions)
        
        # Compute comprehensive metrics
        logger.info("Computing evaluation metrics...")
        metrics = compute_metrics(y_true, y_pred)
        
        # Log all metrics to MLflow
        for metric_name, value in metrics.items():
            mlflow.log_metric(f"test_{metric_name}", value)
        
        # Additional metrics
        within_1_unit = np.mean(np.abs(y_pred - y_true) <= 1.0)
        within_0_5_unit = np.mean(np.abs(y_pred - y_true) <= 0.5)
        
        mlflow.log_metric("test_accuracy_within_1_unit", within_1_unit)
        mlflow.log_metric("test_accuracy_within_0.5_unit", within_0_5_unit)
        
        # Create and save evaluation plots
        logger.info("Creating evaluation plots...")
        plots = create_evaluation_plots(y_true, y_pred, output_dir)
        
        # Log plots to MLflow
        for plot_name, plot_path in plots.items():
            tracker.log_artifact(plot_path, "plots")
        
        # Save detailed predictions
        predictions_df = pd.DataFrame({
            'true_pAff': y_true,
            'predicted_pAff': y_pred,
            'residual': y_pred - y_true,
            'absolute_error': np.abs(y_pred - y_true)
        })
        
        # Add metadata if available
        if all_metadata:
            metadata_df = pd.DataFrame(all_metadata)
            predictions_df = pd.concat([predictions_df, metadata_df[['protein_seq_hash', 'ligand_smiles_hash']]], axis=1)
        
        predictions_path = output_dir / 'detailed_predictions.csv'
        predictions_df.to_csv(predictions_path, index=False)
        tracker.log_artifact(predictions_path, "results")
        
        # Save metrics summary
        metrics_summary = {
            'test_metrics': metrics,
            'additional_metrics': {
                'accuracy_within_1_unit': within_1_unit,
                'accuracy_within_0.5_unit': within_0_5_unit,
                'n_samples': len(y_true)
            },
            'evaluation_timestamp': datetime.now().isoformat()
        }
        
        metrics_path = output_dir / 'evaluation_metrics.json'
        with open(metrics_path, 'w') as f:
            json.dump(metrics_summary, f, indent=2)
        tracker.log_artifact(metrics_path, "results")
        
        # Print results
        logger.info("Evaluation completed!")
        logger.info(f"Test RMSE: {metrics['rmse']:.4f}")
        logger.info(f"Test MAE: {metrics['mae']:.4f}")
        logger.info(f"Test R²: {metrics['r2']:.4f}")
        logger.info(f"Test Spearman R: {metrics['spearman_r']:.4f}")
        logger.info(f"Accuracy within 1 unit: {within_1_unit:.3f}")
        logger.info(f"Accuracy within 0.5 unit: {within_0_5_unit:.3f}")
        
        return metrics_summary

def main():
    parser = argparse.ArgumentParser(description='Evaluate model with MLflow tracking')
    parser.add_argument('--model_path', type=str, required=True, help='Path to trained model')
    parser.add_argument('--test_index', type=str, required=True, help='Test index parquet file')
    parser.add_argument('--prot_manifest', type=str, required=True, help='Protein manifest path')
    parser.add_argument('--lig_manifest', type=str, required=True, help='Ligand manifest path')
    parser.add_argument('--output_dir', type=str, default='outputs/evaluation_mlflow',
                       help='Output directory')
    parser.add_argument('--experiment_name', type=str, default='ToxiGAN_Evaluation',
                       help='MLflow experiment name')
    
    args = parser.parse_args()
    
    # Run evaluation
    results = evaluate_model_with_mlflow(
        model_path=args.model_path,
        test_data_path=args.test_index,
        protein_manifest_path=args.prot_manifest,
        ligand_manifest_path=args.lig_manifest,
        output_dir=args.output_dir,
        experiment_name=args.experiment_name
    )
    
    # Print summary
    print("\n" + "="*50)
    print("MODEL EVALUATION RESULTS")
    print("="*50)
    for metric, value in results['test_metrics'].items():
        print(f"{metric.upper()}: {value:.4f}")
    print(f"ACCURACY (±1 unit): {results['additional_metrics']['accuracy_within_1_unit']:.3f}")
    print(f"ACCURACY (±0.5 unit): {results['additional_metrics']['accuracy_within_0.5_unit']:.3f}")
    print(f"SAMPLES: {results['additional_metrics']['n_samples']}")
    print("="*50)

if __name__ == '__main__':
    main()


