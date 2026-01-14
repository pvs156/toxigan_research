#!/usr/bin/env python3
"""
Hyperparameter Tuning with Optuna and MLflow Integration
"""

import sys
import argparse
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
import pandas as pd
import numpy as np
from pathlib import Path
import json
import logging
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Optuna for hyperparameter optimization
import optuna
from optuna.integration.mlflow import MLflowCallback

# Add src to path for imports
sys.path.append(str(Path(__file__).parent))

try:
    from .config import *
    from .utils_common import *
    from .simple_model import *
    from .mlflow_config import *
    from .run_training_mlflow import ImprovedBindingModel, compute_metrics, train_epoch, validate_epoch
except ImportError:
    from config import *
    from utils_common import *
    from simple_model import *
    from mlflow_config import *
    from run_training_mlflow import ImprovedBindingModel, compute_metrics, train_epoch, validate_epoch

import mlflow
import mlflow.pytorch

class HyperparameterTuner:
    """Hyperparameter tuning with Optuna and MLflow."""
    
    def __init__(self, data_config: dict, device: str, experiment_name: str = "ToxiGAN_Hyperparameter_Tuning"):
        self.data_config = data_config
        self.device = device
        self.experiment_name = experiment_name
        
        # Setup MLflow
        setup_mlflow(experiment_name)
        
        # Load datasets once
        self.load_datasets()
        
    def load_datasets(self):
        """Load training and validation datasets."""
        from run_step3 import BindingAffinityDataset, BindingDataLoader
        
        # Load manifests
        protein_manifest = pd.read_parquet(Path(self.data_config['prot_dir']) / 'protein_manifest.parquet')
        ligand_manifest = pd.read_parquet(Path(self.data_config['lig_dir']) / 'ligand_manifest.parquet')
        
        # Load dataset splits
        train_indices = pd.read_parquet(Path(self.data_config['dataset_dir']) / 'index_train.parquet')['row_index'].values
        val_indices = pd.read_parquet(Path(self.data_config['dataset_dir']) / 'index_val.parquet')['row_index'].values
        samples_df = pd.read_parquet(Path(self.data_config['dataset_dir']) / 'samples.parquet')
        
        # Create datasets
        self.train_dataset = BindingAffinityDataset(samples_df.iloc[train_indices], protein_manifest, ligand_manifest)
        self.val_dataset = BindingAffinityDataset(samples_df.iloc[val_indices], protein_manifest, ligand_manifest) if len(val_indices) > 0 else None
        
        logging.info(f"Loaded datasets: Train={len(self.train_dataset)}, Val={len(self.val_dataset) if self.val_dataset else 0}")
    
    def objective(self, trial):
        """Optuna objective function."""
        
        # Suggest hyperparameters
        params = {
            'batch_size': trial.suggest_categorical('batch_size', [16, 32, 64]),
            'learning_rate': trial.suggest_float('learning_rate', 1e-5, 1e-2, log=True),
            'ligand_hidden': trial.suggest_categorical('ligand_hidden', [32, 64, 128]),
            'protein_hidden': trial.suggest_categorical('protein_hidden', [64, 128, 256]),
            'fusion_hidden': trial.suggest_categorical('fusion_hidden', [64, 128, 256]),
            'dropout': trial.suggest_float('dropout', 0.1, 0.5),
            'weight_decay': trial.suggest_float('weight_decay', 1e-6, 1e-3, log=True),
            'optimizer': trial.suggest_categorical('optimizer', ['adam', 'adamw']),
            'scheduler_patience': trial.suggest_int('scheduler_patience', 3, 10),
            'scheduler_factor': trial.suggest_float('scheduler_factor', 0.3, 0.7)
        }
        
        # Start MLflow run for this trial
        with mlflow.start_run(nested=True):
            # Log trial parameters
            mlflow.log_params(params)
            mlflow.log_param("trial_number", trial.number)
            
            try:
                # Create data loaders
                train_loader = BindingDataLoader(self.train_dataset, params['batch_size'], shuffle=True).get_dataloader()
                val_loader = BindingDataLoader(self.val_dataset, params['batch_size'], shuffle=False).get_dataloader() if self.val_dataset else None
                
                # Create model
                model = ImprovedBindingModel(
                    protein_dim=ESM2_EMBEDDING_DIM,
                    ligand_hidden=params['ligand_hidden'],
                    protein_hidden=params['protein_hidden'],
                    fusion_hidden=params['fusion_hidden'],
                    dropout=params['dropout']
                ).to(self.device)
                
                # Setup optimizer
                if params['optimizer'] == 'adamw':
                    optimizer = optim.AdamW(model.parameters(), 
                                          lr=params['learning_rate'], 
                                          weight_decay=params['weight_decay'])
                else:
                    optimizer = optim.Adam(model.parameters(), 
                                         lr=params['learning_rate'])
                
                # Setup scheduler
                scheduler = optim.lr_scheduler.ReduceLROnPlateau(
                    optimizer, 
                    mode='min', 
                    patience=params['scheduler_patience'], 
                    factor=params['scheduler_factor']
                )
                
                # Loss function
                criterion = nn.MSELoss()
                
                # Training loop (reduced epochs for tuning)
                max_epochs = 30
                best_val_loss = float('inf')
                patience_counter = 0
                early_stopping_patience = 5
                
                for epoch in range(1, max_epochs + 1):
                    # Training
                    train_loss, train_metrics = train_epoch(model, train_loader, optimizer, criterion, self.device)
                    
                    # Validation
                    val_loss, val_metrics = validate_epoch(model, val_loader, criterion, self.device)
                    
                    # Scheduler step
                    scheduler.step(val_loss)
                    
                    # Log metrics
                    mlflow.log_metrics({
                        "train_loss": train_loss,
                        "val_loss": val_loss,
                        "train_r2": train_metrics['r2'],
                        "val_r2": val_metrics['r2'],
                        "train_rmse": train_metrics['rmse'],
                        "val_rmse": val_metrics['rmse']
                    }, step=epoch)
                    
                    # Early stopping check
                    if val_loss < best_val_loss:
                        best_val_loss = val_loss
                        patience_counter = 0
                    else:
                        patience_counter += 1
                        
                    if patience_counter >= early_stopping_patience:
                        mlflow.log_param("early_stopped_epoch", epoch)
                        break
                    
                    # Report intermediate value for pruning
                    trial.report(val_loss, epoch)
                    
                    # Handle pruning
                    if trial.should_prune():
                        mlflow.log_param("pruned", True)
                        mlflow.log_param("pruned_epoch", epoch)
                        raise optuna.exceptions.TrialPruned()
                
                # Log final metrics
                mlflow.log_metric("final_val_loss", best_val_loss)
                mlflow.log_metric("final_val_r2", val_metrics['r2'])
                mlflow.log_param("completed_epochs", epoch)
                
                return best_val_loss
                
            except Exception as e:
                mlflow.log_param("error", str(e))
                logging.error(f"Trial {trial.number} failed: {e}")
                raise
    
    def tune(self, n_trials: int = 50, study_name: str = None, storage: str = None):
        """Run hyperparameter tuning."""
        
        if study_name is None:
            study_name = f"toxigan_tuning_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Create study
        if storage:
            study = optuna.create_study(
                direction='minimize',
                study_name=study_name,
                storage=storage,
                load_if_exists=True,
                pruner=optuna.pruners.MedianPruner(n_startup_trials=5, n_warmup_steps=10)
            )
        else:
            study = optuna.create_study(
                direction='minimize',
                study_name=study_name,
                pruner=optuna.pruners.MedianPruner(n_startup_trials=5, n_warmup_steps=10)
            )
        
        # MLflow callback for Optuna
        mlflc = MLflowCallback(
            tracking_uri=mlflow.get_tracking_uri(),
            metric_name="val_loss"
        )
        
        # Start parent MLflow run
        with mlflow.start_run(run_name=f"hyperparameter_tuning_{study_name}"):
            mlflow.log_param("study_name", study_name)
            mlflow.log_param("n_trials", n_trials)
            mlflow.log_param("device", str(self.device))
            
            # Run optimization
            study.optimize(self.objective, n_trials=n_trials, callbacks=[mlflc])
            
            # Log best results
            best_params = study.best_params
            best_value = study.best_value
            
            mlflow.log_params({f"best_{k}": v for k, v in best_params.items()})
            mlflow.log_metric("best_val_loss", best_value)
            
            # Save study results
            study_results = {
                "best_params": best_params,
                "best_value": best_value,
                "n_trials": len(study.trials),
                "study_name": study_name
            }
            
            # Log study results as artifact
            results_path = Path("hyperparameter_results.json")
            with open(results_path, 'w') as f:
                json.dump(study_results, f, indent=2)
            mlflow.log_artifact(str(results_path))
            results_path.unlink()  # Clean up
            
            logging.info(f"Hyperparameter tuning completed!")
            logging.info(f"Best parameters: {best_params}")
            logging.info(f"Best validation loss: {best_value:.4f}")
            
            return study

def main():
    parser = argparse.ArgumentParser(description='Hyperparameter tuning with Optuna and MLflow')
    parser.add_argument('--prot_dir', type=str, default='outputs/protein_step',
                       help='Protein embeddings directory')
    parser.add_argument('--lig_dir', type=str, default='outputs/ligand_step',
                       help='Ligand graphs directory')
    parser.add_argument('--dataset_dir', type=str, default='outputs/dataset_step',
                       help='Dataset directory')
    parser.add_argument('--n_trials', type=int, default=50, help='Number of trials')
    parser.add_argument('--study_name', type=str, default=None, help='Optuna study name')
    parser.add_argument('--storage', type=str, default=None, 
                       help='Optuna storage URL (e.g., sqlite:///optuna.db)')
    parser.add_argument('--device', type=str, default='auto', help='Device to use')
    parser.add_argument('--seed', type=int, default=42, help='Random seed')
    parser.add_argument('--experiment_name', type=str, default='ToxiGAN_Hyperparameter_Tuning',
                       help='MLflow experiment name')
    
    args = parser.parse_args()
    
    # Setup
    import random
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed(args.seed)
        torch.cuda.manual_seed_all(args.seed)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
    
    device = torch.device('cuda' if torch.cuda.is_available() and args.device != 'cpu' else 'cpu')
    
    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info(f"Starting hyperparameter tuning")
    logger.info(f"Device: {device}")
    logger.info(f"Number of trials: {args.n_trials}")
    
    # Data configuration
    data_config = {
        'prot_dir': args.prot_dir,
        'lig_dir': args.lig_dir,
        'dataset_dir': args.dataset_dir
    }
    
    # Create tuner and run optimization
    tuner = HyperparameterTuner(data_config, device, args.experiment_name)
    study = tuner.tune(args.n_trials, args.study_name, args.storage)
    
    # Print results
    print("\n" + "="*50)
    print("HYPERPARAMETER TUNING RESULTS")
    print("="*50)
    print(f"Best parameters: {study.best_params}")
    print(f"Best validation loss: {study.best_value:.4f}")
    print(f"Number of trials: {len(study.trials)}")
    print("="*50)

if __name__ == '__main__':
    main()

