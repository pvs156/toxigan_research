#!/usr/bin/env python3
"""
Train model with fixed dataset (with drug features and improved labels).

This script:
1. Loads fixed training data (pair_features_fixed.parquet)
2. Prepares data (normalize, split)
3. Trains model with fixed data (290 features: 81 receptor + 81 target + 128 drug)
4. Saves trained model
"""

import sys
from pathlib import Path
import argparse

import pandas as pd
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score, accuracy_score
from tqdm import tqdm
import pickle

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from src.training.model_multiview import HormoNetMultiView
    from src.io.file_paths import PROCESSED, MODELS, REPORTS, ensure_dirs
except ImportError:
    # Define paths directly
    ROOT = Path(__file__).resolve().parents[1]
    PROCESSED = ROOT / "data" / "processed"
    MODELS = ROOT / "models"
    REPORTS = ROOT / "reports"
    
    def ensure_dirs():
        PROCESSED.mkdir(parents=True, exist_ok=True)
        MODELS.mkdir(parents=True, exist_ok=True)
        REPORTS.mkdir(parents=True, exist_ok=True)
    
    # Import model
    sys.path.insert(0, str(Path(__file__).parent))
    from training.model_multiview import HormoNetMultiView

# Output paths
FIXED_DATA = Path("data/interim/pair_features_fixed.parquet")
X_TRAIN_FIXED = PROCESSED / "X_train_fixed.npy"
X_VAL_FIXED = PROCESSED / "X_val_fixed.npy"
X_TEST_FIXED = PROCESSED / "X_test_fixed.npy"
Y_TRAIN_FIXED = PROCESSED / "y_train_fixed.npy"
Y_VAL_FIXED = PROCESSED / "y_val_fixed.npy"
Y_TEST_FIXED = PROCESSED / "y_test_fixed.npy"
SCALER_FIXED = MODELS / "scaler_fixed.pkl"
MODEL_FIXED = MODELS / "hormonet_fixed.pt"
METRICS_FIXED = REPORTS / "training_metrics_fixed.md"

def prepare_data(data_path: Path, random_seed: int = 42):
    """Prepare training data from fixed dataset."""
    ensure_dirs()
    np.random.seed(random_seed)
    
    print("Loading fixed training data...")
    df = pd.read_parquet(data_path)
    print(f"Loaded {len(df)} samples")
    
    # Extract features and labels
    feature_cols = [c for c in df.columns if c.startswith(('rec_', 'tar_', 'drug_'))]
    X = df[feature_cols].values.astype(np.float32)
    y = df['label'].values.astype(np.float32)
    
    print(f"\nFeature matrix: {X.shape}")
    print(f"Labels: {y.shape}")
    print(f"  Positive: {sum(y)} ({sum(y)/len(y)*100:.2f}%)")
    print(f"  Negative: {len(y) - sum(y)} ({(len(y) - sum(y))/len(y)*100:.2f}%)")
    
    # Verify feature dimensions
    rec_cols = [c for c in feature_cols if c.startswith('rec_')]
    tar_cols = [c for c in feature_cols if c.startswith('tar_')]
    drug_cols = [c for c in feature_cols if c.startswith('drug_')]
    print(f"\nFeature breakdown:")
    print(f"  Receptor features: {len(rec_cols)}")
    print(f"  Target features: {len(tar_cols)}")
    print(f"  Drug features: {len(drug_cols)}")
    print(f"  Total features: {len(feature_cols)}")
    
    # Split data: 70% train, 15% val, 15% test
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
    np.save(X_TRAIN_FIXED, X_train)
    np.save(X_VAL_FIXED, X_val)
    np.save(X_TEST_FIXED, X_test)
    np.save(Y_TRAIN_FIXED, y_train)
    np.save(Y_VAL_FIXED, y_val)
    np.save(Y_TEST_FIXED, y_test)
    
    with open(SCALER_FIXED, 'wb') as f:
        pickle.dump(scaler, f)
    
    print(f"\nData saved to {PROCESSED}")
    
    return X_train, X_val, X_test, y_train, y_val, y_test

def load_data():
    """Load preprocessed fixed data."""
    X_train = np.load(X_TRAIN_FIXED)
    X_val = np.load(X_VAL_FIXED)
    y_train = np.load(Y_TRAIN_FIXED)
    y_val = np.load(Y_VAL_FIXED)
    return X_train, X_val, y_train, y_val

def create_loaders(X_train, X_val, y_train, y_val, batch_size=32):
    """Create PyTorch data loaders."""
    train_dataset = TensorDataset(
        torch.FloatTensor(X_train),
        torch.FloatTensor(y_train)
    )
    val_dataset = TensorDataset(
        torch.FloatTensor(X_val),
        torch.FloatTensor(y_val)
    )
    
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False)
    
    return train_loader, val_loader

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
            
            outputs = model(X_batch).squeeze()
            loss = criterion(outputs, y_batch)
            total_loss += loss.item()
            
            probs = torch.sigmoid(outputs).cpu().numpy()
            all_preds.extend(probs)
            all_labels.extend(y_batch.cpu().numpy())
    
    avg_loss = total_loss / len(loader)
    all_preds = np.array(all_preds)
    all_labels = np.array(all_labels)
    
    # Binary predictions
    preds_binary = (all_preds > 0.5).astype(int)
    accuracy = accuracy_score(all_labels, preds_binary)
    
    # AUC
    try:
        auc = roc_auc_score(all_labels, all_preds)
    except ValueError:
        auc = 0.5
    
    return avg_loss, accuracy, auc

def train(epochs=20, batch_size=32, lr=1e-3, device=None, use_class_weights=True):
    """Main training function."""
    ensure_dirs()
    
    if device is None:
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}")
    
    # Load or prepare data
    if not X_TRAIN_FIXED.exists():
        print("\nPreparing fixed training data...")
        X_train, X_val, y_train, y_val, _, _ = prepare_data(FIXED_DATA)
    else:
        print("\nLoading existing preprocessed data...")
        X_train, X_val, y_train, y_val = load_data()
    
    print(f"Train: {X_train.shape}, Val: {X_val.shape}")
    
    # Compute class weights for imbalanced data
    if use_class_weights:
        from sklearn.utils.class_weight import compute_class_weight
        unique_classes = np.unique(y_train)
        # Convert to list for compute_class_weight
        y_train_list = y_train.tolist() if isinstance(y_train, np.ndarray) else y_train
        class_weights = compute_class_weight('balanced', classes=unique_classes, y=y_train_list)
        pos_weight = torch.FloatTensor([class_weights[1] / class_weights[0]]).to(device)
        print(f"\nUsing class weights: positive={pos_weight.item():.2f}x negative")
        criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    else:
        criterion = nn.BCELoss()
    
    # Create loaders
    train_loader, val_loader = create_loaders(X_train, X_val, y_train, y_val, batch_size)
    
    # Initialize model
    input_dim = X_train.shape[1]
    model = HormoNetMultiView(input_dim=input_dim, hidden_dims=[256, 128, 64]).to(device)
    
    # Remove sigmoid if using BCEWithLogitsLoss
    if use_class_weights:
        model.network = nn.Sequential(*list(model.network.children())[:-1])
    
    print(f"\nModel: {model.get_num_params():,} parameters")
    print(f"Input dimension: {input_dim}")
    
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    
    # Training loop
    print(f"\nTraining for {epochs} epochs...")
    best_val_auc = 0
    best_model_state = None
    
    train_losses = []
    val_losses = []
    train_metrics = []
    val_metrics = []
    
    for epoch in range(epochs):
        # Train
        model.train()
        train_loss = 0
        train_preds = []
        train_labels = []
        
        for X_batch, y_batch in tqdm(train_loader, desc=f"Epoch {epoch+1}/{epochs}"):
            X_batch = X_batch.to(device)
            y_batch = y_batch.to(device)
            
            optimizer.zero_grad()
            outputs = model(X_batch).squeeze()
            loss = criterion(outputs, y_batch)
            loss.backward()
            optimizer.step()
            
            train_loss += loss.item()
            probs = torch.sigmoid(outputs).detach().cpu().numpy()
            train_preds.extend(probs)
            train_labels.extend(y_batch.detach().cpu().numpy())
        
        avg_train_loss = train_loss / len(train_loader)
        train_preds = np.array(train_preds)
        train_labels = np.array(train_labels)
        train_preds_binary = (train_preds > 0.5).astype(int)
        train_acc = accuracy_score(train_labels, train_preds_binary)
        
        try:
            train_auc = roc_auc_score(train_labels, train_preds)
        except ValueError:
            train_auc = 0.5
        
        # Validate
        val_loss, val_acc, val_auc = validate(model, val_loader, criterion, device)
        
        train_losses.append(avg_train_loss)
        val_losses.append(val_loss)
        train_metrics.append({'acc': train_acc, 'auc': train_auc})
        val_metrics.append({'acc': val_acc, 'auc': val_auc})
        
        print(f"Epoch {epoch+1}: Train Loss={avg_train_loss:.4f}, Train Acc={train_acc:.4f}, Train AUC={train_auc:.4f}")
        print(f"          Val Loss={val_loss:.4f}, Val Acc={val_acc:.4f}, Val AUC={val_auc:.4f}")
        
        # Save best model
        if val_auc > best_val_auc:
            best_val_auc = val_auc
            best_model_state = model.state_dict().copy()
            print(f"  -> New best model (AUC={val_auc:.4f})")
    
    # Load best model
    if best_model_state is not None:
        model.load_state_dict(best_model_state)
        print(f"\nBest validation AUC: {best_val_auc:.4f}")
    
    # Save model
    torch.save(model.state_dict(), MODEL_FIXED)
    print(f"\nModel saved to {MODEL_FIXED}")
    
    # Save metrics
    with open(METRICS_FIXED, 'w') as f:
        f.write("# Training Metrics - Fixed Data (With Drug Features)\n\n")
        f.write(f"Best Validation AUC: {best_val_auc:.4f}\n\n")
        f.write("## Training History\n\n")
        f.write("| Epoch | Train Loss | Train Acc | Train AUC | Val Loss | Val Acc | Val AUC |\n")
        f.write("|-------|------------|-----------|-----------|----------|---------|----------|\n")
        for i, (tl, vl, tm, vm) in enumerate(zip(train_losses, val_losses, train_metrics, val_metrics)):
            f.write(f"| {i+1} | {tl:.4f} | {tm['acc']:.4f} | {tm['auc']:.4f} | {vl:.4f} | {vm['acc']:.4f} | {vm['auc']:.4f} |\n")
    
    print(f"Metrics saved to {METRICS_FIXED}")

def main():
    parser = argparse.ArgumentParser(description="Train model with fixed data (drug features + improved labels)")
    parser.add_argument("--epochs", type=int, default=20, help="Number of epochs")
    parser.add_argument("--batch_size", type=int, default=32, help="Batch size")
    parser.add_argument("--lr", type=float, default=1e-3, help="Learning rate")
    parser.add_argument("--data", type=Path, default=FIXED_DATA, help="Path to fixed data")
    parser.add_argument("--no_class_weights", action="store_true", help="Don't use class weights")
    
    args = parser.parse_args()
    
    train(
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        use_class_weights=not args.no_class_weights
    )

if __name__ == "__main__":
    main()

