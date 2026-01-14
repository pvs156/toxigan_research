#!/usr/bin/env python3
"""
Stage 4: Full Model Training and Optimization

Comprehensive training pipeline with proper hyperparameters, scheduling, and monitoring.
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
import torch.optim as optim
from torch.utils.data import DataLoader
from torch_geometric.data import Batch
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
from run_step3 import BindingAffinityDataset

class ImprovedBindingModel(nn.Module):
    """Improved binding affinity prediction model with better architecture."""
    
    def __init__(self, protein_dim: int = ESM2_EMBEDDING_DIM, 
                 ligand_hidden: int = 64, protein_hidden: int = 128,
                 fusion_hidden: int = 128, dropout: float = 0.2):
        super().__init__()
        
        # Protein encoder with LayerNorm
        self.protein_encoder = nn.Sequential(
            nn.Linear(protein_dim, protein_hidden * 2),
            nn.LayerNorm(protein_hidden * 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(protein_hidden * 2, protein_hidden),
            nn.LayerNorm(protein_hidden),
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        # Ligand encoder - improved GCN
        from torch_geometric.nn import GCNConv, BatchNorm
        
        self.atom_embedding = nn.Embedding(119, ligand_hidden)  # Atomic numbers 1-118
        self.conv1 = GCNConv(ligand_hidden, ligand_hidden)
        self.bn1 = BatchNorm(ligand_hidden)
        self.conv2 = GCNConv(ligand_hidden, ligand_hidden)
        self.bn2 = BatchNorm(ligand_hidden)
        self.dropout = nn.Dropout(dropout)
        
        # Fusion network
        fusion_input_dim = protein_hidden + ligand_hidden
        self.fusion = nn.Sequential(
            nn.Linear(fusion_input_dim, fusion_hidden),
            nn.LayerNorm(fusion_hidden),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(fusion_hidden, fusion_hidden // 2),
            nn.LayerNorm(fusion_hidden // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(fusion_hidden // 2, 1)
        )
        
        # Initialize weights
        self.apply(self._init_weights)
    
    def _init_weights(self, module):
        """Initialize weights using Xavier/He initialization."""
        if isinstance(module, nn.Linear):
            nn.init.xavier_uniform_(module.weight)
            if module.bias is not None:
                nn.init.zeros_(module.bias)
        elif isinstance(module, nn.Embedding):
            nn.init.xavier_uniform_(module.weight)
    
    def forward(self, ligand_batch, protein_vectors):
        # Encode proteins
        protein_repr = self.protein_encoder(protein_vectors)
        
        # Encode ligands
        x = self.atom_embedding(ligand_batch.z)
        
        # GCN layers
        x = self.conv1(x, ligand_batch.edge_index)
        x = self.bn1(x)
        x = torch.relu(x)
        x = self.dropout(x)
        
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

class EarlyStopping:
    """Early stopping utility."""
    
    def __init__(self, patience: int = 10, min_delta: float = 1e-4, 
                 restore_best_weights: bool = True):
        self.patience = patience
        self.min_delta = min_delta
        self.restore_best_weights = restore_best_weights
        self.best_loss = float('inf')
        self.counter = 0
        self.best_weights = None
        
    def __call__(self, val_loss, model):
        if val_loss < self.best_loss - self.min_delta:
            self.best_loss = val_loss
            self.counter = 0
            if self.restore_best_weights:
                self.best_weights = {k: v.cpu().clone() for k, v in model.state_dict().items()}
        else:
            self.counter += 1
            
        if self.counter >= self.patience:
            if self.restore_best_weights and self.best_weights:
                model.load_state_dict(self.best_weights)
            return True
        return False

def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """Compute comprehensive metrics."""
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    mae = mean_absolute_error(y_true, y_pred)
    r2 = r2_score(y_true, y_pred)
    
    # Correlation metrics
    pearson_r, _ = pearsonr(y_true, y_pred)
    spearman_r, _ = spearmanr(y_true, y_pred)
    
    return {
        'rmse': rmse,
        'mae': mae,
        'r2': r2,
        'pearson_r': pearson_r,
        'spearman_r': spearman_r
    }

def train_epoch(model: nn.Module, dataloader: DataLoader, optimizer: optim.Optimizer,
                criterion: nn.Module, device: str) -> Tuple[float, Dict[str, float]]:
    """Train for one epoch."""
    model.train()
    
    total_loss = 0.0
    all_preds = []
    all_targets = []
    
    for batch in tqdm(dataloader, desc="Training", leave=False):
        # Move to device
        ligand_batch = batch['ligand_batch'].to(device)
        protein_vectors = batch['protein_vectors'].to(device)
        targets = batch['pAff'].to(device)
        
        # Zero gradients
        optimizer.zero_grad()
        
        # Forward pass
        predictions = model(ligand_batch, protein_vectors)
        loss = criterion(predictions, targets)
        
        # Backward pass
        loss.backward()
        
        # Gradient clipping
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        
        # Update weights
        optimizer.step()
        
        # Accumulate metrics
        total_loss += loss.item()
        all_preds.extend(predictions.detach().cpu().numpy())
        all_targets.extend(targets.detach().cpu().numpy())
    
    avg_loss = total_loss / len(dataloader)
    metrics = compute_metrics(np.array(all_targets), np.array(all_preds))
    
    return avg_loss, metrics

def validate_epoch(model: nn.Module, dataloader: DataLoader, criterion: nn.Module,
                  device: str) -> Tuple[float, Dict[str, float]]:
    """Validate for one epoch."""
    if dataloader is None or len(dataloader) == 0:
        return 0.0, {'rmse': 0.0, 'mae': 0.0, 'r2': 0.0, 'pearson_r': 0.0, 'spearman_r': 0.0}
    
    model.eval()
    
    total_loss = 0.0
    all_preds = []
    all_targets = []
    
    with torch.no_grad():
        for batch in tqdm(dataloader, desc="Validation", leave=False):
            # Move to device
            ligand_batch = batch['ligand_batch'].to(device)
            protein_vectors = batch['protein_vectors'].to(device)
            targets = batch['pAff'].to(device)
            
            # Forward pass
            predictions = model(ligand_batch, protein_vectors)
            loss = criterion(predictions, targets)
            
            # Accumulate metrics
            total_loss += loss.item()
            all_preds.extend(predictions.cpu().numpy())
            all_targets.extend(targets.cpu().numpy())
    
    avg_loss = total_loss / len(dataloader)
    metrics = compute_metrics(np.array(all_targets), np.array(all_preds))
    
    return avg_loss, metrics

def create_training_plots(train_losses: List[float], val_losses: List[float],
                         train_metrics: List[Dict], val_metrics: List[Dict],
                         lr_history: List[float], output_dir: Path):
    """Create comprehensive training plots."""
    
    epochs = range(1, len(train_losses) + 1)
    
    # Set style
    plt.style.use('default')
    sns.set_palette("husl")
    
    # 1. Loss curves
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 12))
    
    ax1.plot(epochs, train_losses, 'b-', label='Train', linewidth=2)
    if val_losses and len(val_losses) > 0 and val_losses[0] != 0:
        ax1.plot(epochs, val_losses, 'r-', label='Validation', linewidth=2)
    ax1.set_title('Loss Curves', fontsize=14, fontweight='bold')
    ax1.set_xlabel('Epoch')
    ax1.set_ylabel('MSE Loss')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    ax1.set_yscale('log')
    
    # 2. RMSE curves
    train_rmse = [m['rmse'] for m in train_metrics]
    ax2.plot(epochs, train_rmse, 'b-', label='Train', linewidth=2)
    if val_metrics and len(val_metrics) > 0 and 'rmse' in val_metrics[0]:
        val_rmse = [m['rmse'] for m in val_metrics]
        ax2.plot(epochs, val_rmse, 'r-', label='Validation', linewidth=2)
    ax2.set_title('RMSE Curves', fontsize=14, fontweight='bold')
    ax2.set_xlabel('Epoch')
    ax2.set_ylabel('RMSE')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # 3. R² curves
    train_r2 = [m['r2'] for m in train_metrics]
    ax3.plot(epochs, train_r2, 'b-', label='Train', linewidth=2)
    if val_metrics and len(val_metrics) > 0 and 'r2' in val_metrics[0]:
        val_r2 = [m['r2'] for m in val_metrics]
        ax3.plot(epochs, val_r2, 'r-', label='Validation', linewidth=2)
    ax3.set_title('R² Score Curves', fontsize=14, fontweight='bold')
    ax3.set_xlabel('Epoch')
    ax3.set_ylabel('R² Score')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    # 4. Learning rate schedule
    if lr_history:
        ax4.plot(epochs[:len(lr_history)], lr_history, 'g-', linewidth=2)
        ax4.set_title('Learning Rate Schedule', fontsize=14, fontweight='bold')
        ax4.set_xlabel('Epoch')
        ax4.set_ylabel('Learning Rate')
        ax4.set_yscale('log')
        ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_dir / 'training_curves.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # Separate LR plot
    if lr_history:
        fig, ax = plt.subplots(1, 1, figsize=(10, 6))
        ax.plot(epochs[:len(lr_history)], lr_history, 'g-', linewidth=2, marker='o', markersize=4)
        ax.set_title('Learning Rate Schedule', fontsize=16, fontweight='bold')
        ax.set_xlabel('Epoch', fontsize=12)
        ax.set_ylabel('Learning Rate', fontsize=12)
        ax.set_yscale('log')
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(output_dir / 'lr_schedule.png', dpi=300, bbox_inches='tight')
        plt.close()

def print_training_summary(train_losses: List[float], val_losses: List[float],
                          train_metrics: List[Dict], val_metrics: List[Dict],
                          best_epoch: int, logger):
    """Print comprehensive training summary."""
    
    logger.info("=" * 80)
    logger.info("TRAINING SUMMARY")
    logger.info("=" * 80)
    
    # Create summary table
    logger.info(f"{'Epoch':<8} {'Train Loss':<12} {'Val Loss':<12} {'Val MAE':<10} {'Val R²':<10} {'Val RMSE':<10}")
    logger.info("-" * 70)
    
    # Show first 5, best, and last 5 epochs
    epochs_to_show = []
    
    # First 5
    epochs_to_show.extend(range(min(5, len(train_losses))))
    
    # Best epoch
    if best_epoch not in epochs_to_show:
        epochs_to_show.append(best_epoch)
    
    # Last 5
    start_last = max(0, len(train_losses) - 5)
    epochs_to_show.extend(range(start_last, len(train_losses)))
    
    # Remove duplicates and sort
    epochs_to_show = sorted(list(set(epochs_to_show)))
    
    for i in epochs_to_show:
        epoch_num = i + 1
        train_loss = train_losses[i]
        val_loss = val_losses[i] if i < len(val_losses) else 0.0
        val_mae = val_metrics[i]['mae'] if i < len(val_metrics) else 0.0
        val_r2 = val_metrics[i]['r2'] if i < len(val_metrics) else 0.0
        val_rmse = val_metrics[i]['rmse'] if i < len(val_metrics) else 0.0
        
        marker = " *" if i == best_epoch else ""
        logger.info(f"{epoch_num:<8} {train_loss:<12.4f} {val_loss:<12.4f} {val_mae:<10.3f} {val_r2:<10.3f} {val_rmse:<10.3f}{marker}")
    
    logger.info("")
    logger.info(f"Best epoch: {best_epoch + 1}")
    if best_epoch < len(val_metrics):
        best_metrics = val_metrics[best_epoch]
        logger.info(f"Best validation metrics:")
        logger.info(f"  RMSE: {best_metrics['rmse']:.3f}")
        logger.info(f"  MAE: {best_metrics['mae']:.3f}")
        logger.info(f"  R²: {best_metrics['r2']:.3f}")
        logger.info(f"  Pearson R: {best_metrics['pearson_r']:.3f}")
        logger.info(f"  Spearman R: {best_metrics['spearman_r']:.3f}")
    
    logger.info("=" * 80)

def main():
    parser = argparse.ArgumentParser(description="Stage 4: Full Model Training")
    parser.add_argument("--dataset-dir", type=Path, default=DATASET_OUTPUT_DIR,
                       help="Dataset directory")
    parser.add_argument("--protein-dir", type=Path, default=PROTEIN_OUTPUT_DIR,
                       help="Protein features directory")
    parser.add_argument("--ligand-dir", type=Path, default=LIGAND_OUTPUT_DIR,
                       help="Ligand features directory")
    parser.add_argument("--save-dir", type=Path, default=Path("outputs/models"),
                       help="Model save directory")
    parser.add_argument("--log-dir", type=Path, default=Path("outputs/training_logs"),
                       help="Training logs directory")
    parser.add_argument("--epochs", type=int, default=80,
                       help="Number of training epochs")
    parser.add_argument("--batch-size", type=int, default=32,
                       help="Batch size")
    parser.add_argument("--learning-rate", type=float, default=1e-3,
                       help="Initial learning rate")
    parser.add_argument("--optimizer", type=str, default="adamw", choices=["adam", "adamw", "sgd"],
                       help="Optimizer type")
    parser.add_argument("--weight-decay", type=float, default=1e-5,
                       help="Weight decay")
    parser.add_argument("--scheduler", type=str, default="plateau", choices=["plateau", "cosine", "step"],
                       help="Learning rate scheduler")
    parser.add_argument("--early-stopping", type=int, default=10,
                       help="Early stopping patience")
    parser.add_argument("--device", type=str, default="auto",
                       help="Device for training")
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
    
    # Create output directories
    args.save_dir.mkdir(parents=True, exist_ok=True)
    args.log_dir.mkdir(parents=True, exist_ok=True)
    
    # Setup logging
    log_file = args.log_dir / "training_log.txt"
    logger = setup_logging(log_file)
    
    start_time = time.time()
    
    logger.info("=== Stage 4: Full Model Training ===")
    logger.info(f"Dataset directory: {args.dataset_dir}")
    logger.info(f"Save directory: {args.save_dir}")
    logger.info(f"Log directory: {args.log_dir}")
    logger.info(f"Epochs: {args.epochs}")
    logger.info(f"Batch size: {args.batch_size}")
    logger.info(f"Learning rate: {args.learning_rate}")
    logger.info(f"Optimizer: {args.optimizer}")
    logger.info(f"Weight decay: {args.weight_decay}")
    logger.info(f"Scheduler: {args.scheduler}")
    logger.info(f"Early stopping: {args.early_stopping}")
    logger.info(f"Device: {device}")
    
    try:
        # Load data
        logger.info("Loading dataset...")
        
        samples_df = pd.read_parquet(args.dataset_dir / "samples.parquet")
        split_assignments = pd.read_parquet(args.dataset_dir / "split_assignments.parquet")
        protein_manifest = pd.read_parquet(args.protein_dir / "protein_manifest.parquet")
        ligand_manifest = pd.read_parquet(args.ligand_dir / "ligand_manifest.parquet")
        
        # Get split indices
        train_indices = split_assignments[split_assignments['split'] == 'train'].index.tolist()
        val_indices = split_assignments[split_assignments['split'] == 'val'].index.tolist()
        test_indices = split_assignments[split_assignments['split'] == 'test'].index.tolist()
        
        # If no proper splits, create them
        if len(val_indices) == 0:
            logger.warning("No validation split found. Creating 80/20 train/val split.")
            n_samples = len(samples_df)
            split_point = int(0.8 * n_samples)
            train_indices = list(range(split_point))
            val_indices = list(range(split_point, n_samples))
        
        logger.info(f"Dataset sizes: Train={len(train_indices)}, Val={len(val_indices)}, Test={len(test_indices)}")
        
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
            pin_memory=True if device == "cuda" else False
        )
        
        val_loader = DataLoader(
            val_dataset,
            batch_size=args.batch_size,
            shuffle=False,
            collate_fn=collate_training_batch,
            num_workers=0,
            pin_memory=True if device == "cuda" else False
        ) if val_dataset else None
        
        logger.info(f"Created data loaders: {len(train_loader)} train batches, {len(val_loader) if val_loader else 0} val batches")
        
        # Create improved model
        logger.info("Creating improved model...")
        model = ImprovedBindingModel(
            protein_dim=ESM2_EMBEDDING_DIM,
            ligand_hidden=64,
            protein_hidden=128,
            fusion_hidden=128,
            dropout=0.2
        ).to(device)
        
        # Count parameters
        total_params = sum(p.numel() for p in model.parameters())
        trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
        logger.info(f"Model parameters: {total_params:,} total, {trainable_params:,} trainable")
        
        # Setup optimizer
        if args.optimizer == "adam":
            optimizer = optim.Adam(model.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay)
        elif args.optimizer == "adamw":
            optimizer = optim.AdamW(model.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay)
        elif args.optimizer == "sgd":
            optimizer = optim.SGD(model.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay, momentum=0.9)
        
        # Setup scheduler
        if args.scheduler == "plateau":
            scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', patience=5, factor=0.5)
        elif args.scheduler == "cosine":
            scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)
        elif args.scheduler == "step":
            scheduler = optim.lr_scheduler.StepLR(optimizer, step_size=20, gamma=0.5)
        
        # Setup loss and early stopping
        criterion = nn.MSELoss()
        early_stopping = EarlyStopping(patience=args.early_stopping)
        
        # Training loop
        logger.info("Starting training...")
        
        train_losses = []
        val_losses = []
        train_metrics_history = []
        val_metrics_history = []
        lr_history = []
        best_val_loss = float('inf')
        best_epoch = 0
        
        for epoch in range(args.epochs):
            logger.info(f"Epoch {epoch + 1}/{args.epochs}")
            
            # Train
            train_loss, train_metrics = train_epoch(model, train_loader, optimizer, criterion, device)
            
            # Validate
            val_loss, val_metrics = validate_epoch(model, val_loader, criterion, device)
            
            # Record metrics
            train_losses.append(train_loss)
            val_losses.append(val_loss)
            train_metrics_history.append(train_metrics)
            val_metrics_history.append(val_metrics)
            lr_history.append(optimizer.param_groups[0]['lr'])
            
            # Log progress
            logger.info(f"  Train Loss: {train_loss:.4f}, RMSE: {train_metrics['rmse']:.3f}, R²: {train_metrics['r2']:.3f}")
            if val_loader:
                logger.info(f"  Val Loss: {val_loss:.4f}, RMSE: {val_metrics['rmse']:.3f}, R²: {val_metrics['r2']:.3f}")
            
            # Save best model
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                best_epoch = epoch
                torch.save({
                    'epoch': epoch,
                    'model_state_dict': model.state_dict(),
                    'optimizer_state_dict': optimizer.state_dict(),
                    'val_loss': val_loss,
                    'val_metrics': val_metrics,
                    'train_loss': train_loss,
                    'train_metrics': train_metrics,
                    'config': {
                        'model_type': 'ImprovedBindingModel',
                        'batch_size': args.batch_size,
                        'learning_rate': args.learning_rate,
                        'optimizer': args.optimizer,
                        'scheduler': args.scheduler
                    }
                }, args.save_dir / "best_model.pt")
                logger.info(f"  New best model saved (epoch {epoch + 1})")
            
            # Learning rate scheduling
            if args.scheduler == "plateau":
                scheduler.step(val_loss)
            else:
                scheduler.step()
            
            # Early stopping
            if early_stopping(val_loss, model):
                logger.info(f"Early stopping triggered at epoch {epoch + 1}")
                break
        
        # Save final model
        torch.save({
            'epoch': epoch,
            'model_state_dict': model.state_dict(),
            'optimizer_state_dict': optimizer.state_dict(),
            'val_loss': val_loss,
            'val_metrics': val_metrics,
            'config': {
                'model_type': 'ImprovedBindingModel',
                'batch_size': args.batch_size,
                'learning_rate': args.learning_rate,
                'optimizer': args.optimizer,
                'scheduler': args.scheduler
            }
        }, args.save_dir / "last_model.pt")
        
        # Create training plots
        logger.info("Creating training plots...")
        create_training_plots(train_losses, val_losses, train_metrics_history, 
                            val_metrics_history, lr_history, args.log_dir)
        
        # Save training history
        training_history = {
            'train_losses': train_losses,
            'val_losses': val_losses,
            'train_metrics': train_metrics_history,
            'val_metrics': val_metrics_history,
            'lr_history': lr_history,
            'best_epoch': best_epoch,
            'best_val_loss': best_val_loss
        }
        
        with open(args.log_dir / "training_log.json", 'w') as f:
            json.dump(training_history, f, indent=2, default=str)
        
        # Print training summary
        print_training_summary(train_losses, val_losses, train_metrics_history, 
                             val_metrics_history, best_epoch, logger)
        
        # Runtime summary
        end_time = time.time()
        runtime = end_time - start_time
        
        logger.info("=== Training Complete ===")
        logger.info(f"Runtime: {runtime:.2f} seconds ({runtime/60:.1f} minutes)")
        logger.info(f"Best model saved to: {args.save_dir / 'best_model.pt'}")
        logger.info(f"Training logs saved to: {args.log_dir}")
        
    except Exception as e:
        logger.error(f"Training failed: {e}")
        raise

if __name__ == "__main__":
    main()
