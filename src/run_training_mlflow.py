#!/usr/bin/env python3
"""
Enhanced Training Script with MLflow Tracking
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
from tqdm import tqdm
import json
import matplotlib.pyplot as plt
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from scipy.stats import spearmanr, pearsonr
import warnings
warnings.filterwarnings('ignore')

# Add src to path for imports
sys.path.append(str(Path(__file__).parent))

try:
    from .config import *
    from .utils_common import *
    from .simple_model import *
    from .mlflow_config import *
except ImportError:
    from config import *
    from utils_common import *
    from simple_model import *
    from mlflow_config import *

# MLflow imports
import mlflow
import mlflow.pytorch

class ImprovedBindingModel(nn.Module):
    """Enhanced GCN-based binding affinity prediction model."""
    
    def __init__(self, protein_dim: int = ESM2_EMBEDDING_DIM, ligand_hidden: int = 64, 
                 protein_hidden: int = 128, fusion_hidden: int = 128, dropout: float = 0.2):
        super().__init__()
        
        # Protein encoder: MLP with LayerNorm
        self.protein_encoder = nn.Sequential(
            nn.Linear(protein_dim, protein_hidden),
            nn.LayerNorm(protein_hidden),
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        # Ligand encoder: GCN with BatchNorm
        from torch_geometric.nn import GCNConv, BatchNorm, global_mean_pool
        
        self.atom_embedding = nn.Embedding(119, ligand_hidden)  # Atomic numbers 1-118
        self.conv1 = GCNConv(ligand_hidden, ligand_hidden)
        self.bn1 = BatchNorm(ligand_hidden)
        self.conv2 = GCNConv(ligand_hidden, ligand_hidden)
        self.bn2 = BatchNorm(ligand_hidden)
        
        # Fusion and prediction head
        self.fusion = nn.Sequential(
            nn.Linear(ligand_hidden + protein_hidden, fusion_hidden),
            nn.LayerNorm(fusion_hidden),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(fusion_hidden, fusion_hidden // 2),
            nn.LayerNorm(fusion_hidden // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(fusion_hidden // 2, 1)
        )

    def forward(self, ligand_batch, protein_vectors):
        # Protein encoding
        protein_repr = self.protein_encoder(protein_vectors)
        
        # Ligand encoding
        x = self.atom_embedding(ligand_batch.z)
        x = self.conv1(x, ligand_batch.edge_index)
        x = self.bn1(x)
        x = torch.relu(x)
        
        x = self.conv2(x, ligand_batch.edge_index)
        x = self.bn2(x)
        x = torch.relu(x)
        
        # Global pooling
        from torch_geometric.nn import global_mean_pool
        ligand_repr = global_mean_pool(x, ligand_batch.batch)
        
        # Fusion and prediction
        combined = torch.cat([ligand_repr, protein_repr], dim=1)
        predictions = self.fusion(combined).squeeze(-1)
        
        return predictions

def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    """Compute comprehensive evaluation metrics."""
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    mae = mean_absolute_error(y_true, y_pred)
    r2 = r2_score(y_true, y_pred)
    
    # Correlation metrics
    spearman_r, spearman_p = spearmanr(y_true, y_pred)
    pearson_r, pearson_p = pearsonr(y_true, y_pred)
    
    return {
        'rmse': rmse,
        'mae': mae,
        'r2': r2,
        'spearman_r': spearman_r,
        'spearman_p': spearman_p,
        'pearson_r': pearson_r,
        'pearson_p': pearson_p
    }

def train_epoch(model: nn.Module, dataloader: DataLoader, optimizer: optim.Optimizer,
                criterion: nn.Module, device: str) -> tuple:
    """Train for one epoch."""
    model.train()
    total_loss = 0.0
    all_predictions = []
    all_targets = []
    
    for batch in tqdm(dataloader, desc="Training", leave=False):
        optimizer.zero_grad()
        
        # Move data to device
        ligand_batch = batch['ligand_batch'].to(device)
        protein_vectors = batch['protein_vectors'].to(device)
        targets = batch['pAff'].to(device)
        
        # Forward pass
        predictions = model(ligand_batch, protein_vectors)
        loss = criterion(predictions, targets)
        
        # Backward pass
        loss.backward()
        optimizer.step()
        
        total_loss += loss.item()
        all_predictions.extend(predictions.detach().cpu().numpy())
        all_targets.extend(targets.detach().cpu().numpy())
    
    avg_loss = total_loss / len(dataloader)
    metrics = compute_metrics(np.array(all_targets), np.array(all_predictions))
    
    return avg_loss, metrics

def validate_epoch(model: nn.Module, dataloader: DataLoader, criterion: nn.Module,
                  device: str) -> tuple:
    """Validate for one epoch."""
    if dataloader is None or len(dataloader) == 0:
        return 0.0, {'rmse': 0.0, 'mae': 0.0, 'r2': 0.0, 'spearman_r': 0.0, 'pearson_r': 0.0}
    
    model.eval()
    total_loss = 0.0
    all_predictions = []
    all_targets = []
    
    with torch.no_grad():
        for batch in tqdm(dataloader, desc="Validation", leave=False):
            # Move data to device
            ligand_batch = batch['ligand_batch'].to(device)
            protein_vectors = batch['protein_vectors'].to(device)
            targets = batch['pAff'].to(device)
            
            # Forward pass
            predictions = model(ligand_batch, protein_vectors)
            loss = criterion(predictions, targets)
            
            total_loss += loss.item()
            all_predictions.extend(predictions.cpu().numpy())
            all_targets.extend(targets.cpu().numpy())
    
    avg_loss = total_loss / len(dataloader)
    metrics = compute_metrics(np.array(all_targets), np.array(all_predictions))
    
    return avg_loss, metrics

def create_training_plots(training_log: dict, save_dir: Path):
    """Create and save training plots."""
    epochs = list(range(1, len(training_log['train_loss']) + 1))
    
    # Loss curves
    plt.figure(figsize=(12, 4))
    
    plt.subplot(1, 2, 1)
    plt.plot(epochs, training_log['train_loss'], label='Train Loss', marker='o')
    plt.plot(epochs, training_log['val_loss'], label='Val Loss', marker='s')
    plt.xlabel('Epoch')
    plt.ylabel('Loss')
    plt.title('Training and Validation Loss')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.subplot(1, 2, 2)
    plt.plot(epochs, training_log['train_r2'], label='Train R²', marker='o')
    plt.plot(epochs, training_log['val_r2'], label='Val R²', marker='s')
    plt.xlabel('Epoch')
    plt.ylabel('R² Score')
    plt.title('Training and Validation R²')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    loss_curve_path = save_dir / 'training_curves.png'
    plt.savefig(loss_curve_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    # Learning rate schedule
    if 'learning_rate' in training_log:
        plt.figure(figsize=(8, 4))
        plt.plot(epochs, training_log['learning_rate'], marker='o')
        plt.xlabel('Epoch')
        plt.ylabel('Learning Rate')
        plt.title('Learning Rate Schedule')
        plt.grid(True, alpha=0.3)
        plt.yscale('log')
        
        lr_schedule_path = save_dir / 'lr_schedule.png'
        plt.savefig(lr_schedule_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        return loss_curve_path, lr_schedule_path
    
    return loss_curve_path, None

def main():
    parser = argparse.ArgumentParser(description='Train binding affinity model with MLflow tracking')
    parser.add_argument('--prot_dir', type=str, default='outputs/protein_step',
                       help='Protein embeddings directory')
    parser.add_argument('--lig_dir', type=str, default='outputs/ligand_step',
                       help='Ligand graphs directory')
    parser.add_argument('--dataset_dir', type=str, default='outputs/dataset_step',
                       help='Dataset directory')
    parser.add_argument('--epochs', type=int, default=80, help='Number of epochs')
    parser.add_argument('--batch_size', type=int, default=32, help='Batch size')
    parser.add_argument('--learning_rate', type=float, default=1e-3, help='Learning rate')
    parser.add_argument('--optimizer', type=str, default='adamw', choices=['adam', 'adamw', 'sgd'])
    parser.add_argument('--scheduler', type=str, default='plateau', choices=['plateau', 'step', 'cosine'])
    parser.add_argument('--early_stopping', type=int, default=10, help='Early stopping patience')
    parser.add_argument('--device', type=str, default='auto', help='Device to use')
    parser.add_argument('--save_dir', type=str, default='outputs/models', help='Model save directory')
    parser.add_argument('--log_dir', type=str, default='outputs/training_logs', help='Log directory')
    parser.add_argument('--seed', type=int, default=42, help='Random seed')
    parser.add_argument('--experiment_name', type=str, default='ToxiGAN_Training',
                       help='MLflow experiment name')
    parser.add_argument('--run_name', type=str, default=None, help='MLflow run name')
    
    args = parser.parse_args()
    
    # Setup
    import random
    import torch
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed(args.seed)
        torch.cuda.manual_seed_all(args.seed)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
    
    device = torch.device('cuda' if torch.cuda.is_available() and args.device != 'cpu' else 'cpu')
    
    # Create directories
    save_dir = Path(args.save_dir)
    log_dir = Path(args.log_dir)
    save_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)
    
    # Start MLflow run
    run_name = args.run_name or f"training_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    with MLflowRun(run_name, args.experiment_name) as tracker:
        # Log experiment configuration
        config = create_experiment_config(
            stage="training",
            model_config={
                "architecture": "ImprovedBindingModel",
                "protein_dim": ESM2_EMBEDDING_DIM,
                "ligand_hidden": 64,
                "protein_hidden": 128,
                "fusion_hidden": 128,
                "dropout": 0.2
            },
            training_config={
                "epochs": args.epochs,
                "batch_size": args.batch_size,
                "learning_rate": args.learning_rate,
                "optimizer": args.optimizer,
                "scheduler": args.scheduler,
                "early_stopping": args.early_stopping,
                "device": str(device),
                "seed": args.seed
            },
            data_config={
                "protein_dir": args.prot_dir,
                "ligand_dir": args.lig_dir,
                "dataset_dir": args.dataset_dir
            }
        )
        
        log_hyperparameters(config)
        log_code_version()
        
        # Log dataset information
        log_dataset_info(Path(args.dataset_dir) / "samples.parquet", "training_samples")
        
        logger.info(f"Starting training with MLflow tracking")
        logger.info(f"Experiment: {args.experiment_name}")
        logger.info(f"Run: {run_name}")
        logger.info(f"Device: {device}")
        
        # Load datasets (using existing dataset loading code)
        sys.path.append(str(Path(__file__).parent))
        try:
            from run_step3 import BindingAffinityDataset
        except ImportError:
            from src.run_step3 import BindingAffinityDataset
        
        from torch_geometric.data import Batch
        
        def collate_training_batch(batch):
            """Custom collate function for training batches."""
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
        
        # Load manifests
        protein_manifest = pd.read_parquet(Path(args.prot_dir) / 'protein_manifest.parquet')
        ligand_manifest = pd.read_parquet(Path(args.lig_dir) / 'ligand_manifest.parquet')
        
        # Load dataset splits
        train_indices = pd.read_parquet(Path(args.dataset_dir) / 'index_train.parquet')['sample_idx'].values
        val_indices = pd.read_parquet(Path(args.dataset_dir) / 'index_val.parquet')['sample_idx'].values
        samples_df = pd.read_parquet(Path(args.dataset_dir) / 'samples.parquet')
        
        # Create datasets
        train_dataset = BindingAffinityDataset(samples_df.iloc[train_indices], protein_manifest, ligand_manifest)
        val_dataset = BindingAffinityDataset(samples_df.iloc[val_indices], protein_manifest, ligand_manifest) if len(val_indices) > 0 else None
        
        # Create data loaders
        train_loader = DataLoader(
            train_dataset,
            batch_size=args.batch_size,
            shuffle=True,
            collate_fn=collate_training_batch,
            num_workers=0,
            pin_memory=True if device.type == "cuda" else False
        )
        val_loader = DataLoader(
            val_dataset,
            batch_size=args.batch_size,
            shuffle=False,
            collate_fn=collate_training_batch,
            num_workers=0,
            pin_memory=True if device.type == "cuda" else False
        ) if val_dataset else None
        
        # Log dataset sizes
        mlflow.log_param("train_size", len(train_dataset))
        mlflow.log_param("val_size", len(val_dataset) if val_dataset else 0)
        
        # Create model
        model = ImprovedBindingModel(
            protein_dim=ESM2_EMBEDDING_DIM,
            ligand_hidden=64,
            protein_hidden=128,
            fusion_hidden=128,
            dropout=0.2
        ).to(device)
        
        # Log model info
        total_params = sum(p.numel() for p in model.parameters())
        trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
        mlflow.log_param("total_parameters", total_params)
        mlflow.log_param("trainable_parameters", trainable_params)
        
        # Setup optimizer
        if args.optimizer == 'adamw':
            optimizer = optim.AdamW(model.parameters(), lr=args.learning_rate, weight_decay=1e-5)
        elif args.optimizer == 'adam':
            optimizer = optim.Adam(model.parameters(), lr=args.learning_rate)
        else:
            optimizer = optim.SGD(model.parameters(), lr=args.learning_rate, momentum=0.9)
        
        # Setup scheduler
        if args.scheduler == "plateau":
            scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', patience=5, factor=0.5)
        elif args.scheduler == "step":
            scheduler = optim.lr_scheduler.StepLR(optimizer, step_size=20, gamma=0.5)
        else:
            scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)
        
        # Loss function
        criterion = nn.MSELoss()
        
        # Training loop
        best_val_loss = float('inf')
        patience_counter = 0
        best_model_path = None
        training_log = {
            'train_loss': [], 'val_loss': [], 'train_r2': [], 'val_r2': [],
            'train_rmse': [], 'val_rmse': [], 'learning_rate': []
        }
        
        logger.info("Starting training loop...")
        
        for epoch in range(1, args.epochs + 1):
            # Training
            train_loss, train_metrics = train_epoch(model, train_loader, optimizer, criterion, device)
            
            # Validation
            val_loss, val_metrics = validate_epoch(model, val_loader, criterion, device)
            
            # Scheduler step
            if args.scheduler == "plateau":
                scheduler.step(val_loss)
            else:
                scheduler.step()
            
            current_lr = optimizer.param_groups[0]['lr']
            
            # Log to MLflow
            log_training_epoch(
                epoch=epoch,
                train_loss=train_loss,
                val_loss=val_loss,
                train_metrics=train_metrics,
                val_metrics=val_metrics,
                learning_rate=current_lr
            )
            
            # Store for plotting
            training_log['train_loss'].append(train_loss)
            training_log['val_loss'].append(val_loss)
            training_log['train_r2'].append(train_metrics['r2'])
            training_log['val_r2'].append(val_metrics['r2'])
            training_log['train_rmse'].append(train_metrics['rmse'])
            training_log['val_rmse'].append(val_metrics['rmse'])
            training_log['learning_rate'].append(current_lr)
            
            # Print progress
            logger.info(f"Epoch {epoch}/{args.epochs}")
            logger.info(f"  Train Loss: {train_loss:.4f}, RMSE: {train_metrics['rmse']:.4f}, R²: {train_metrics['r2']:.4f}")
            if val_loader:
                logger.info(f"  Val Loss: {val_loss:.4f}, RMSE: {val_metrics['rmse']:.4f}, R²: {val_metrics['r2']:.4f}")
            logger.info(f"  Learning Rate: {current_lr:.2e}")
            
            # Save best model
            if val_loader and val_loss < best_val_loss:
                best_val_loss = val_loss
                patience_counter = 0
                
                # Save model checkpoint
                checkpoint = {
                    'epoch': epoch,
                    'model_state_dict': model.state_dict(),
                    'optimizer_state_dict': optimizer.state_dict(),
                    'scheduler_state_dict': scheduler.state_dict(),
                    'train_loss': train_loss,
                    'val_loss': val_loss,
                    'config': config
                }
                
                best_model_path = save_dir / 'best_model.pt'
                torch.save(checkpoint, best_model_path)
                
                # Log model to MLflow
                mlflow.pytorch.log_model(
                    model, 
                    "best_model",
                    registered_model_name=f"ToxiGAN_BindingModel_{run_name}"
                )
                
                logger.info(f"  New best model saved (Val Loss: {val_loss:.4f})")
                
            elif val_loader:
                patience_counter += 1
                
            # Early stopping
            if patience_counter >= args.early_stopping:
                logger.info(f"Early stopping triggered after {epoch} epochs")
                mlflow.log_param("early_stopped", True)
                mlflow.log_param("early_stop_epoch", epoch)
                break
        
        # Save final model
        final_checkpoint = {
            'epoch': epoch,
            'model_state_dict': model.state_dict(),
            'optimizer_state_dict': optimizer.state_dict(),
            'scheduler_state_dict': scheduler.state_dict(),
            'train_loss': train_loss,
            'val_loss': val_loss,
            'config': config
        }
        
        final_model_path = save_dir / 'last_model.pt'
        torch.save(final_checkpoint, final_model_path)
        
        # Create and log training plots
        loss_curve_path, lr_schedule_path = create_training_plots(training_log, log_dir)
        tracker.log_artifact(loss_curve_path, "plots")
        if lr_schedule_path:
            tracker.log_artifact(lr_schedule_path, "plots")
        
        # Save and log training log
        training_log_path = log_dir / 'training_log.json'
        with open(training_log_path, 'w') as f:
            json.dump(training_log, f, indent=2)
        tracker.log_artifact(training_log_path, "logs")
        
        # Log final metrics
        mlflow.log_metric("final_train_loss", train_loss)
        mlflow.log_metric("final_val_loss", val_loss)
        mlflow.log_metric("final_train_r2", train_metrics['r2'])
        mlflow.log_metric("final_val_r2", val_metrics['r2'])
        mlflow.log_metric("best_val_loss", best_val_loss)
        
        # Log model artifacts
        if best_model_path and best_model_path.exists():
            tracker.log_artifact(best_model_path, "models")
        tracker.log_artifact(final_model_path, "models")
        
        logger.info("Training completed successfully!")
        logger.info(f"Best validation loss: {best_val_loss:.4f}")
        logger.info(f"Final train R²: {train_metrics['r2']:.4f}")
        logger.info(f"Final val R²: {val_metrics['r2']:.4f}")

if __name__ == '__main__':
    main()
