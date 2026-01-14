"""
Training script for HormoNet with real biological labels.

Handles class imbalance using weighted loss.
"""
from __future__ import annotations
import argparse
import pandas as pd
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score, accuracy_score
from sklearn.utils.class_weight import compute_class_weight
import pickle
import time
from pathlib import Path

from .model_multiview import HormoNetMultiView
from ..io.file_paths import MODELS, REPORTS, PROCESSED, ensure_dirs

LABELED_DATA = Path("data/processed/pair_features_with_labels.parquet")
X_TRAIN_REAL = PROCESSED / "X_train_real.npy"
X_VAL_REAL = PROCESSED / "X_val_real.npy"
X_TEST_REAL = PROCESSED / "X_test_real.npy"
Y_TRAIN_REAL = PROCESSED / "y_train_real.npy"
Y_VAL_REAL = PROCESSED / "y_val_real.npy"
Y_TEST_REAL = PROCESSED / "y_test_real.npy"
SCALER_REAL = MODELS / "scaler_real.pkl"
HORMONET_REAL_MODEL = MODELS / "hormonet_real.pt"
TRAINING_METRICS_REAL = REPORTS / "training_metrics_real.md"

def prepare_data_with_real_labels(random_seed=42):
    """Prepare training data with real interaction labels."""
    ensure_dirs()
    np.random.seed(random_seed)
    
    print("Loading labeled pairwise features...")
    df = pd.read_parquet(LABELED_DATA)
    print(f"Loaded {len(df)} pairs")
    
    # Extract features and labels
    feature_cols = [c for c in df.columns if c.startswith(('rec_', 'tar_', 'drug_'))]
    X = df[feature_cols].values.astype(np.float32)
    y = df['label'].values.astype(np.float32)
    
    print(f"\nFeature matrix: {X.shape}")
    print(f"Labels: {y.shape}")
    print(f"  Positive: {sum(y)} ({sum(y)/len(y)*100:.2f}%)")
    print(f"  Negative: {len(y) - sum(y)} ({(len(y) - sum(y))/len(y)*100:.2f}%)")
    
    # Split data
    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=0.30, random_state=random_seed, stratify=y
    )
    
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.50, random_state=random_seed, stratify=y_temp
    )
    
    print(f"\nData split:")
    print(f"  Train: {len(X_train)} ({sum(y_train)} positive)")
    print(f"  Val:   {len(X_val)} ({sum(y_val)} positive)")
    print(f"  Test:  {len(X_test)} ({sum(y_test)} positive)")
    
    # Standardize
    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train)
    X_val = scaler.transform(X_val)
    X_test = scaler.transform(X_test)
    
    # Save
    np.save(X_TRAIN_REAL, X_train)
    np.save(X_VAL_REAL, X_val)
    np.save(X_TEST_REAL, X_test)
    np.save(Y_TRAIN_REAL, y_train)
    np.save(Y_VAL_REAL, y_val)
    np.save(Y_TEST_REAL, y_test)
    
    with open(SCALER_REAL, 'wb') as f:
        pickle.dump(scaler, f)
    
    print(f"\nData saved to {PROCESSED}")
    
    return X_train, X_val, X_test, y_train, y_val, y_test

def load_data():
    """Load preprocessed real-label data."""
    X_train = np.load(X_TRAIN_REAL)
    X_val = np.load(X_VAL_REAL)
    y_train = np.load(Y_TRAIN_REAL)
    y_val = np.load(Y_VAL_REAL)
    return X_train, X_val, y_train, y_val

def create_loaders(X_train, X_val, y_train, y_val, batch_size=32):
    """Create data loaders."""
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
    
    # Handle edge case where all labels are same class
    try:
        auc = roc_auc_score(all_labels, all_preds)
    except ValueError:
        auc = 0.5
    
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
    
    try:
        auc = roc_auc_score(all_labels, all_preds)
    except ValueError:
        auc = 0.5
    
    return avg_loss, accuracy, auc

def train(epochs=40, batch_size=32, lr=1e-3, use_class_weights=True, device=None):
    """Main training function with real labels."""
    ensure_dirs()
    
    if device is None:
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}")
    
    # Load or prepare data
    if not X_TRAIN_REAL.exists():
        print("\nPreparing data with real labels...")
        X_train, X_val, y_train, y_val, _, _ = prepare_data_with_real_labels()
    else:
        print("\nLoading existing data...")
        X_train, X_val, y_train, y_val = load_data()
    
    print(f"Train: {X_train.shape}, Val: {X_val.shape}")
    
    # Compute class weights for imbalanced data
    if use_class_weights:
        unique_classes = np.unique(y_train)
        class_weights = compute_class_weight('balanced', classes=unique_classes, y=y_train)
        pos_weight = torch.FloatTensor([class_weights[1] / class_weights[0]]).to(device)
        print(f"\nUsing class weights: positive={pos_weight.item():.2f}x negative")
        criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    else:
        criterion = nn.BCELoss()
    
    # Create loaders
    train_loader, val_loader = create_loaders(X_train, X_val, y_train, y_val, batch_size)
    
    # Initialize model
    input_dim = X_train.shape[1]
    
    # Use model WITHOUT final sigmoid if using BCEWithLogitsLoss
    if use_class_weights:
        from .model_multiview import HormoNetMultiView
        # We need a version without sigmoid for BCEWithLogitsLoss
        model = HormoNetMultiView(input_dim=input_dim, hidden_dims=[256, 128, 64]).to(device)
        # Remove the sigmoid from the model for BCEWithLogitsLoss
        model.network = nn.Sequential(*list(model.network.children())[:-1])
    else:
        model = HormoNetMultiView(input_dim=input_dim, hidden_dims=[256, 128, 64]).to(device)
    
    print(f"\nModel: {model.get_num_params():,} parameters")
    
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
            torch.save(model.state_dict(), HORMONET_REAL_MODEL)
            print(f"  -> Saved best model (val_auc={val_auc:.4f})")
    
    elapsed = time.time() - start_time
    print(f"\nTraining complete in {elapsed:.1f}s")
    print(f"Best validation AUC: {best_val_auc:.4f}")
    
    # Save training report
    with open(TRAINING_METRICS_REAL, 'w') as f:
        f.write("# HormoNet Real-Label Training Report\n\n")
        f.write("## Configuration\n\n")
        f.write(f"- Epochs: {epochs}\n")
        f.write(f"- Batch size: {batch_size}\n")
        f.write(f"- Learning rate: {lr}\n")
        f.write(f"- Device: {device}\n")
        f.write(f"- Input dimensions: {input_dim}\n")
        f.write(f"- Model parameters: {model.get_num_params():,}\n")
        f.write(f"- Class weights: {'Yes' if use_class_weights else 'No'}\n\n")
        
        f.write("## Training Data\n\n")
        f.write(f"- Train samples: {len(X_train)} ({sum(y_train)} positive, {len(y_train) - sum(y_train)} negative)\n")
        f.write(f"- Validation samples: {len(X_val)} ({sum(y_val)} positive, {len(y_val) - sum(y_val)} negative)\n")
        f.write(f"- Class ratio: {sum(y_train)/len(y_train)*100:.2f}% positive\n\n")
        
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
        f.write("- Using realistic biological interaction labels\n")
        f.write("- Class imbalance handled with weighted loss\n")
        f.write("- Multi-view model (protein + drug features)\n")
    
    print(f"\nTraining report saved to: {TRAINING_METRICS_REAL}")
    print(f"Model saved to: {HORMONET_REAL_MODEL}")
    
    return history, best_val_auc

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Train HormoNet with real labels')
    parser.add_argument('--epochs', type=int, default=40, help='Number of epochs')
    parser.add_argument('--batch-size', type=int, default=32, help='Batch size')
    parser.add_argument('--lr', type=float, default=1e-3, help='Learning rate')
    parser.add_argument('--no-class-weights', action='store_true', help='Disable class weights')
    args = parser.parse_args()
    
    history, best_auc = train(
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        use_class_weights=not args.no_class_weights
    )
    print("\n[OK] Real-label training complete!")

