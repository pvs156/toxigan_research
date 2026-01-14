"""
Training script for multi-view HormoNet model.
"""
from __future__ import annotations
import argparse
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.metrics import roc_auc_score, accuracy_score
from tqdm import tqdm
import time
from pathlib import Path

from .model_multiview import HormoNetMultiView
from ..io.file_paths import PROCESSED, MODELS, REPORTS, ensure_dirs

X_TRAIN_MV = PROCESSED / "X_train_multiview.npy"
X_VAL_MV = PROCESSED / "X_val_multiview.npy"
Y_TRAIN_MV = PROCESSED / "y_train_multiview.npy"
Y_VAL_MV = PROCESSED / "y_val_multiview.npy"
HORMONET_MV_MODEL = MODELS / "hormonet_multiview.pt"
TRAINING_METRICS_MV = REPORTS / "training_metrics_multiview.md"

def load_data():
    """Load preprocessed multi-view training data."""
    X_train = np.load(X_TRAIN_MV)
    X_val = np.load(X_VAL_MV)
    y_train = np.load(Y_TRAIN_MV)
    y_val = np.load(Y_VAL_MV)
    return X_train, X_val, y_train, y_val

def create_loaders(X_train, X_val, y_train, y_val, batch_size=32):
    """Create PyTorch data loaders."""
    train_dataset = TensorDataset(
        torch.FloatTensor(X_train),
        torch.FloatTensor(y_train).unsqueeze(1)
    )
    val_dataset = TensorDataset(
        torch.FloatTensor(X_val),
        torch.FloatTensor(y_val).unsqueeze(1)
    )
    
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False)
    
    return train_loader, val_loader

def train_epoch(model, loader, criterion, optimizer, device):
    """Train for one epoch."""
    model.train()
    total_loss = 0
    all_preds = []
    all_labels = []
    
    for X_batch, y_batch in loader:
        X_batch = X_batch.to(device)
        y_batch = y_batch.to(device)
        
        optimizer.zero_grad()
        outputs = model(X_batch)
        loss = criterion(outputs, y_batch)
        loss.backward()
        optimizer.step()
        
        total_loss += loss.item() * len(X_batch)
        all_preds.extend(outputs.detach().cpu().numpy())
        all_labels.extend(y_batch.cpu().numpy())
    
    avg_loss = total_loss / len(loader.dataset)
    all_preds = np.array(all_preds).flatten()
    all_labels = np.array(all_labels).flatten()
    
    accuracy = accuracy_score(all_labels, (all_preds > 0.5).astype(int))
    auc = roc_auc_score(all_labels, all_preds)
    
    return avg_loss, accuracy, auc

def validate(model, loader, criterion, device):
    """Validate model."""
    model.eval()
    total_loss = 0
    all_preds = []
    all_labels = []
    
    with torch.no_grad():
        for X_batch, y_batch in loader:
            X_batch = X_batch.to(device)
            y_batch = y_batch.to(device)
            
            outputs = model(X_batch)
            loss = criterion(outputs, y_batch)
            
            total_loss += loss.item() * len(X_batch)
            all_preds.extend(outputs.cpu().numpy())
            all_labels.extend(y_batch.cpu().numpy())
    
    avg_loss = total_loss / len(loader.dataset)
    all_preds = np.array(all_preds).flatten()
    all_labels = np.array(all_labels).flatten()
    
    accuracy = accuracy_score(all_labels, (all_preds > 0.5).astype(int))
    auc = roc_auc_score(all_labels, all_preds)
    
    return avg_loss, accuracy, auc

def train(epochs=30, batch_size=32, lr=1e-3, device=None):
    """Main training function."""
    ensure_dirs()
    
    if device is None:
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}")
    
    # Load data
    print("\nLoading data...")
    X_train, X_val, y_train, y_val = load_data()
    print(f"Train: {X_train.shape}, Val: {X_val.shape}")
    
    # Create loaders
    train_loader, val_loader = create_loaders(X_train, X_val, y_train, y_val, batch_size)
    
    # Initialize model
    input_dim = X_train.shape[1]
    model = HormoNetMultiView(input_dim=input_dim, hidden_dims=[256, 128, 64]).to(device)
    print(f"\nModel: {model.get_num_params():,} parameters")
    
    # Loss and optimizer
    criterion = nn.BCELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    
    # Training loop
    print(f"\nTraining for {epochs} epochs...")
    best_val_auc = 0
    history = {
        'train_loss': [], 'train_acc': [], 'train_auc': [],
        'val_loss': [], 'val_acc': [], 'val_auc': []
    }
    
    start_time = time.time()
    
    for epoch in range(epochs):
        train_loss, train_acc, train_auc = train_epoch(
            model, train_loader, criterion, optimizer, device
        )
        val_loss, val_acc, val_auc = validate(
            model, val_loader, criterion, device
        )
        
        history['train_loss'].append(train_loss)
        history['train_acc'].append(train_acc)
        history['train_auc'].append(train_auc)
        history['val_loss'].append(val_loss)
        history['val_acc'].append(val_acc)
        history['val_auc'].append(val_auc)
        
        print(f"Epoch {epoch+1}/{epochs}: "
              f"Train Loss={train_loss:.4f}, Acc={train_acc:.4f}, AUC={train_auc:.4f} | "
              f"Val Loss={val_loss:.4f}, Acc={val_acc:.4f}, AUC={val_auc:.4f}")
        
        # Save best model
        if val_auc > best_val_auc:
            best_val_auc = val_auc
            torch.save(model.state_dict(), HORMONET_MV_MODEL)
            print(f"  -> Saved best model (val_auc={val_auc:.4f})")
    
    elapsed = time.time() - start_time
    print(f"\nTraining complete in {elapsed:.1f}s")
    print(f"Best validation AUC: {best_val_auc:.4f}")
    
    # Save training report
    with open(TRAINING_METRICS_MV, 'w') as f:
        f.write("# HormoNet Multi-View Training Report\n\n")
        f.write("## Configuration\n\n")
        f.write(f"- Epochs: {epochs}\n")
        f.write(f"- Batch size: {batch_size}\n")
        f.write(f"- Learning rate: {lr}\n")
        f.write(f"- Device: {device}\n")
        f.write(f"- Input dimensions: {input_dim} (51 receptor + 51 target + 128 drug)\n")
        f.write(f"- Model parameters: {model.get_num_params():,}\n")
        f.write(f"- Architecture: Multi-view (protein + drug embeddings)\n\n")
        
        f.write("## Training Data\n\n")
        f.write(f"- Train samples: {len(X_train)}\n")
        f.write(f"- Validation samples: {len(X_val)}\n")
        f.write(f"- Features: {input_dim}\n")
        f.write(f"  - Receptor features: 51\n")
        f.write(f"  - Target features: 51\n")
        f.write(f"  - Drug embeddings: 128\n\n")
        
        f.write("## Final Metrics\n\n")
        f.write(f"- Best validation AUC: {best_val_auc:.4f}\n")
        f.write(f"- Final train loss: {history['train_loss'][-1]:.4f}\n")
        f.write(f"- Final train accuracy: {history['train_acc'][-1]:.4f}\n")
        f.write(f"- Final train AUC: {history['train_auc'][-1]:.4f}\n")
        f.write(f"- Final val loss: {history['val_loss'][-1]:.4f}\n")
        f.write(f"- Final val accuracy: {history['val_acc'][-1]:.4f}\n")
        f.write(f"- Final val AUC: {history['val_auc'][-1]:.4f}\n\n")
        
        f.write("## Training History\n\n")
        f.write("| Epoch | Train Loss | Train Acc | Train AUC | Val Loss | Val Acc | Val AUC |\n")
        f.write("|-------|-----------|-----------|-----------|----------|---------|----------|\n")
        for i in range(epochs):
            f.write(f"| {i+1:2d} | {history['train_loss'][i]:.4f} | "
                   f"{history['train_acc'][i]:.4f} | {history['train_auc'][i]:.4f} | "
                   f"{history['val_loss'][i]:.4f} | {history['val_acc'][i]:.4f} | "
                   f"{history['val_auc'][i]:.4f} |\n")
        
        f.write(f"\n## Notes\n\n")
        f.write("- Using synthetic binary labels for baseline testing\n")
        f.write("- Multi-view model combines protein and drug features\n")
        f.write("- Expected accuracy ~50% due to random labels\n")
        f.write("- Replace with real interaction labels for production\n")
    
    print(f"\nTraining report saved to: {TRAINING_METRICS_MV}")
    print(f"Model saved to: {HORMONET_MV_MODEL}")
    
    return history, best_val_auc

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Train HormoNet multi-view')
    parser.add_argument('--epochs', type=int, default=30, help='Number of epochs')
    parser.add_argument('--batch-size', type=int, default=32, help='Batch size')
    parser.add_argument('--lr', type=float, default=1e-3, help='Learning rate')
    args = parser.parse_args()
    
    history, best_auc = train(epochs=args.epochs, batch_size=args.batch_size, lr=args.lr)
    print("\n[OK] Multi-view training complete!")




















