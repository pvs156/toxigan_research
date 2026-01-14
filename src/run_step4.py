#!/usr/bin/env python3
"""
Stage 4: Model Training

Train a hybrid GNN model for drug-receptor binding prediction.
"""
import os
import sys
import json
import time
import argparse
from pathlib import Path
from typing import Dict, List, Tuple, Optional

import pandas as pd
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torch_geometric.data import Batch
from sklearn.metrics import mean_squared_error, mean_absolute_error
from scipy.stats import spearmanr, pearsonr
from tqdm import tqdm
import matplotlib.pyplot as plt

# Add src to path
sys.path.append(str(Path(__file__).parent))
from config import *
from utils_common import *
from simple_model import SimpleBindingModel, BindingLoss, create_simple_model
from run_step3 import BindingAffinityDataset

class BindingDataLoader:
    """Custom data loader for binding affinity dataset."""
    
    def __init__(self, dataset: BindingAffinityDataset, batch_size: int = 32, 
                 shuffle: bool = True, num_workers: int = 0):
        self.dataset = dataset
        self.batch_size = batch_size
        self.shuffle = shuffle
        self.num_workers = num_workers
        
    def collate_fn(self, batch):
        """Custom collate function for PyTorch Geometric graphs."""
        ligand_graphs = [item['ligand_graph'] for item in batch]
        protein_vectors = torch.stack([item['protein_vector'] for item in batch])
        pAff_values = torch.stack([item['pAff'] for item in batch])
        
        # Batch the graphs
        ligand_batch = Batch.from_data_list(ligand_graphs)
        
        return {
            'ligand_batch': ligand_batch,
            'protein_vectors': protein_vectors,
            'pAff': pAff_values,
            'seq_hashes': [item['seq_hash'] for item in batch],
            'smiles_hashes': [item['smiles_hash'] for item in batch]
        }
    
    def get_dataloader(self):
        return DataLoader(
            self.dataset,
            batch_size=self.batch_size,
            shuffle=self.shuffle,
            num_workers=self.num_workers,
            collate_fn=self.collate_fn
        )

class EarlyStopping:
    """Early stopping utility."""
    
    def __init__(self, patience: int = 10, min_delta: float = 0.001, 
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
                self.best_weights = model.state_dict().copy()
        else:
            self.counter += 1
            
        if self.counter >= self.patience:
            if self.restore_best_weights and self.best_weights:
                model.load_state_dict(self.best_weights)
            return True
        return False

def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """Compute regression metrics."""
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    mae = mean_absolute_error(y_true, y_pred)
    
    # Correlation metrics
    pearson_r, pearson_p = pearsonr(y_true, y_pred)
    spearman_r, spearman_p = spearmanr(y_true, y_pred)
    
    return {
        'rmse': rmse,
        'mae': mae,
        'pearson_r': pearson_r,
        'pearson_p': pearson_p,
        'spearman_r': spearman_r,
        'spearman_p': spearman_p
    }

def train_epoch(model: nn.Module, dataloader: DataLoader, optimizer: torch.optim.Optimizer,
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
        
        # Forward pass
        optimizer.zero_grad()
        predictions = model(ligand_batch, protein_vectors)
        loss = criterion(predictions, targets)
        
        # Backward pass
        loss.backward()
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
        return 0.0, {'rmse': 0.0, 'mae': 0.0, 'spearman': 0.0, 'pearson': 0.0}
    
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

def plot_training_curves(train_losses: List[float], val_losses: List[float], 
                        train_metrics: List[Dict], val_metrics: List[Dict],
                        output_dir: Path):
    """Plot training curves."""
    epochs = range(1, len(train_losses) + 1)
    
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    
    # Loss curves
    axes[0, 0].plot(epochs, train_losses, 'b-', label='Train')
    axes[0, 0].plot(epochs, val_losses, 'r-', label='Validation')
    axes[0, 0].set_title('Loss Curves')
    axes[0, 0].set_xlabel('Epoch')
    axes[0, 0].set_ylabel('Loss')
    axes[0, 0].legend()
    axes[0, 0].grid(True)
    
    # RMSE curves
    train_rmse = [m['rmse'] for m in train_metrics]
    val_rmse = [m['rmse'] for m in val_metrics]
    axes[0, 1].plot(epochs, train_rmse, 'b-', label='Train')
    axes[0, 1].plot(epochs, val_rmse, 'r-', label='Validation')
    axes[0, 1].set_title('RMSE Curves')
    axes[0, 1].set_xlabel('Epoch')
    axes[0, 1].set_ylabel('RMSE')
    axes[0, 1].legend()
    axes[0, 1].grid(True)
    
    # Pearson correlation
    train_pearson = [m['pearson_r'] for m in train_metrics]
    val_pearson = [m['pearson_r'] for m in val_metrics]
    axes[1, 0].plot(epochs, train_pearson, 'b-', label='Train')
    axes[1, 0].plot(epochs, val_pearson, 'r-', label='Validation')
    axes[1, 0].set_title('Pearson Correlation')
    axes[1, 0].set_xlabel('Epoch')
    axes[1, 0].set_ylabel('Pearson R')
    axes[1, 0].legend()
    axes[1, 0].grid(True)
    
    # Spearman correlation
    train_spearman = [m['spearman_r'] for m in train_metrics]
    val_spearman = [m['spearman_r'] for m in val_metrics]
    axes[1, 1].plot(epochs, train_spearman, 'b-', label='Train')
    axes[1, 1].plot(epochs, val_spearman, 'r-', label='Validation')
    axes[1, 1].set_title('Spearman Correlation')
    axes[1, 1].set_xlabel('Epoch')
    axes[1, 1].set_ylabel('Spearman R')
    axes[1, 1].legend()
    axes[1, 1].grid(True)
    
    plt.tight_layout()
    plt.savefig(output_dir / "training_curves.png", dpi=300, bbox_inches='tight')
    plt.close()

def main():
    parser = argparse.ArgumentParser(description="Stage 4: Model Training")
    parser.add_argument("--dataset-dir", type=Path, default=DATASET_OUTPUT_DIR,
                       help="Dataset directory")
    parser.add_argument("--protein-dir", type=Path, default=PROTEIN_OUTPUT_DIR,
                       help="Protein features directory")
    parser.add_argument("--ligand-dir", type=Path, default=LIGAND_OUTPUT_DIR,
                       help="Ligand features directory")
    parser.add_argument("--output-dir", type=Path, default=MODEL_OUTPUT_DIR,
                       help="Output directory")
    # Using simple GCN model - no gnn-type argument needed
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE,
                       help="Batch size")
    parser.add_argument("--learning-rate", type=float, default=LEARNING_RATE,
                       help="Learning rate")
    parser.add_argument("--max-epochs", type=int, default=MAX_EPOCHS,
                       help="Maximum epochs")
    parser.add_argument("--patience", type=int, default=EARLY_STOPPING_PATIENCE,
                       help="Early stopping patience")
    parser.add_argument("--device", type=str, default=DEVICE,
                       help="Device for training")
    
    args = parser.parse_args()
    
    # Set up
    set_random_seeds()
    create_output_directories()
    
    # Set up logging
    log_file = args.output_dir / "run_log.txt"
    logger = setup_logging(log_file)
    
    logger.info("=== Stage 4: Model Training ===")
    logger.info(f"Dataset directory: {args.dataset_dir}")
    logger.info(f"Output directory: {args.output_dir}")
    logger.info(f"Model type: Simple GCN")
    logger.info(f"Batch size: {args.batch_size}")
    logger.info(f"Learning rate: {args.learning_rate}")
    logger.info(f"Device: {args.device}")
    
    # Load data
    logger.info("Loading dataset...")
    
    samples_df = pd.read_parquet(args.dataset_dir / "samples.parquet")
    protein_manifest = pd.read_parquet(args.protein_dir / "protein_manifest.parquet")
    ligand_manifest = pd.read_parquet(args.ligand_dir / "ligand_manifest.parquet")
    
    # Load split indices
    train_indices = pd.read_parquet(args.dataset_dir / "index_train.parquet")['sample_idx'].values
    val_indices = pd.read_parquet(args.dataset_dir / "index_val.parquet")['sample_idx'].values
    test_indices = pd.read_parquet(args.dataset_dir / "index_test.parquet")['sample_idx'].values
    
    logger.info(f"Dataset sizes: Train={len(train_indices)}, Val={len(val_indices)}, Test={len(test_indices)}")
    
    # Create datasets
    full_dataset = BindingAffinityDataset(samples_df, protein_manifest, ligand_manifest)
    
    train_dataset = BindingAffinityDataset(samples_df.iloc[train_indices], protein_manifest, ligand_manifest)
    val_dataset = BindingAffinityDataset(samples_df.iloc[val_indices], protein_manifest, ligand_manifest) if len(val_indices) > 0 else None
    test_dataset = BindingAffinityDataset(samples_df.iloc[test_indices], protein_manifest, ligand_manifest) if len(test_indices) > 0 else None
    
    # Create data loaders
    train_loader = BindingDataLoader(train_dataset, args.batch_size, shuffle=True).get_dataloader()
    val_loader = BindingDataLoader(val_dataset, args.batch_size, shuffle=False).get_dataloader() if val_dataset else None
    test_loader = BindingDataLoader(test_dataset, args.batch_size, shuffle=False).get_dataloader() if test_dataset else None
    
    val_batches = len(val_loader) if val_loader else 0
    logger.info(f"Data loaders created: {len(train_loader)} train batches, {val_batches} val batches")
    
    # Create model
    logger.info(f"Creating simple GCN model...")
    model = create_simple_model(
        protein_dim=ESM2_EMBEDDING_DIM,
        device=args.device
    )
    
    # Count parameters
    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    logger.info(f"Model parameters: {total_params:,} total, {trainable_params:,} trainable")
    
    # Loss and optimizer
    criterion = BindingLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=args.learning_rate)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', patience=5, factor=0.5)
    
    # Early stopping
    early_stopping = EarlyStopping(patience=args.patience)
    
    # Training loop
    logger.info("Starting training...")
    start_time = time.time()
    
    train_losses = []
    val_losses = []
    train_metrics_history = []
    val_metrics_history = []
    
    best_val_loss = float('inf')
    
    for epoch in range(1, args.max_epochs + 1):
        logger.info(f"Epoch {epoch}/{args.max_epochs}")
        
        # Train
        train_loss, train_metrics = train_epoch(model, train_loader, optimizer, criterion, args.device)
        
        # Validate
        val_loss, val_metrics = validate_epoch(model, val_loader, criterion, args.device)
        
        # Learning rate scheduling
        scheduler.step(val_loss)
        
        # Store metrics
        train_losses.append(train_loss)
        val_losses.append(val_loss)
        train_metrics_history.append(train_metrics)
        val_metrics_history.append(val_metrics)
        
        # Log progress
        logger.info(f"  Train Loss: {train_loss:.4f}, RMSE: {train_metrics['rmse']:.4f}, "
                   f"Pearson R: {train_metrics['pearson_r']:.4f}")
        
        if val_loader:
            logger.info(f"  Val Loss: {val_loss:.4f}, RMSE: {val_metrics['rmse']:.4f}, "
                       f"Pearson R: {val_metrics['pearson_r']:.4f}")
        
        # Save best model
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            torch.save({
                'epoch': epoch,
                'model_state_dict': model.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'val_loss': val_loss,
                'val_metrics': val_metrics,
                'config': {
                    'gnn_type': 'simple_gcn',
                    'batch_size': args.batch_size,
                    'learning_rate': args.learning_rate
                }
            }, args.output_dir / "best_model.pt")
        
        # Early stopping
        if early_stopping(val_loss, model):
            logger.info(f"Early stopping at epoch {epoch}")
            break
    
    # Training complete
    end_time = time.time()
    training_time = end_time - start_time
    logger.info(f"Training completed in {training_time:.2f} seconds")
    
    # Plot training curves
    plot_training_curves(train_losses, val_losses, train_metrics_history, 
                         val_metrics_history, args.output_dir)
    
    # Final evaluation on test set
    logger.info("Evaluating on test set...")
    model.load_state_dict(torch.load(args.output_dir / "best_model.pt")['model_state_dict'])
    test_loss, test_metrics = validate_epoch(model, test_loader, criterion, args.device)
    
    logger.info("=== Final Test Results ===")
    logger.info(f"Test Loss: {test_loss:.4f}")
    logger.info(f"Test RMSE: {test_metrics['rmse']:.4f}")
    logger.info(f"Test MAE: {test_metrics['mae']:.4f}")
    logger.info(f"Test Pearson R: {test_metrics['pearson_r']:.4f} (p={test_metrics['pearson_p']:.2e})")
    logger.info(f"Test Spearman R: {test_metrics['spearman_r']:.4f} (p={test_metrics['spearman_p']:.2e})")
    
    # Save training history
    training_history = {
        'train_losses': train_losses,
        'val_losses': val_losses,
        'train_metrics': train_metrics_history,
        'val_metrics': val_metrics_history,
        'test_metrics': test_metrics,
        'training_time': training_time,
        'best_epoch': len(train_losses),
        'config': {
            'gnn_type': args.gnn_type,
            'batch_size': args.batch_size,
            'learning_rate': args.learning_rate,
            'max_epochs': args.max_epochs,
            'patience': args.patience
        }
    }
    
    with open(args.output_dir / "training_history.json", 'w') as f:
        json.dump(training_history, f, indent=2, default=str)
    
    # Save final model
    torch.save({
        'model_state_dict': model.state_dict(),
        'test_metrics': test_metrics,
        'config': training_history['config']
    }, args.output_dir / "final_model.pt")
    
    logger.info(f"=== Stage 4 Complete ===")
    logger.info(f"Best model saved: {args.output_dir / 'best_model.pt'}")
    logger.info(f"Training curves: {args.output_dir / 'training_curves.png'}")

if __name__ == "__main__":
    main()
