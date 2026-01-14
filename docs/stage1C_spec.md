# Stage 1C Specification: Model Training and Evaluation Setup

## Overview
Build a complete training pipeline using pairwise features from Stage 1B to train a baseline HormoNet classifier for hormone-drug interaction prediction.

## Key Components

### 1. Data Preparation (`prepare_data.py`)
**Responsibilities:**
- Load pairwise features from Stage 1B
- Extract numeric features (102 dimensions: 51 receptor + 51 target)
- Generate synthetic binary labels (until real data available)
- Standardize features using StandardScaler
- Split into train/val/test (70%/15%/15%)
- Save preprocessed arrays and scaler

**Outputs:**
- `X_train.npy`, `X_val.npy`, `X_test.npy`
- `y_train.npy`, `y_val.npy`, `y_test.npy`
- `scaler.pkl`

### 2. Model Architecture (`model.py`)
**HormoNetBaseline:**
```
Input (102) -> Linear(128) -> ReLU -> Dropout(0.3)
           -> Linear(64) -> ReLU -> Dropout(0.3)
           -> Linear(1) -> Sigmoid
```

**Parameters:** 21,505 trainable parameters

### 3. Training Pipeline (`train.py`)
**Configuration:**
- Loss: Binary Cross-Entropy
- Optimizer: Adam (lr=0.001)
- Batch size: 32
- Epochs: 30 (default)

**Features:**
- Early stopping based on validation AUC
- Metric tracking (loss, accuracy, AUC)
- Model checkpoint saving
- Training history logging

**Outputs:**
- `hormonet_baseline.pt` (trained weights)
- `training_metrics.md` (comprehensive report)

### 4. Evaluation (`evaluate.py`)
**Metrics Computed:**
- Accuracy, Precision, Recall, F1 Score, AUC
- Confusion matrix (visual + numeric)

**Outputs:**
- `confusion_matrix.png`
- Updated `training_metrics.md` with test results

## Usage

### Complete Pipeline
```bash
# Step 1: Prepare data
python -m src.training.prepare_data

# Step 2: Train model
python -m src.training.train --epochs 30

# Step 3: Evaluate
python -m src.training.evaluate
```

### Quick Test
```bash
python -m src.training.train --epochs 5
python -m src.training.evaluate
```

## Expected Results

### With Synthetic Labels (Current)
- Accuracy: ~50% (random baseline)
- AUC: ~0.50-0.57
- Model architecture verified functional

### With Real Labels (Future)
- Accuracy: 70-85% (expected)
- AUC: 0.75-0.90 (expected)
- Depends on data quality and class balance

## Acceptance Criteria

### Data Preparation ✅
- [x] No missing values in splits
- [x] Feature count = 102
- [x] Split ratios ≈ 70/15/15
- [x] Standardization verified

### Training ✅
- [x] Model trains without errors
- [x] Validation loss tracked
- [x] Metrics saved to report
- [x] Weights saved successfully

### Evaluation ✅
- [x] All metrics computed
- [x] Confusion matrix generated
- [x] Report updated with test results
- [x] Performance near 50% (synthetic labels)

## Technical Details

**Dependencies:**
- PyTorch ≥2.0.0
- scikit-learn ≥1.3.0
- matplotlib ≥3.7.0
- seaborn ≥0.12.0

**Compute:**
- Training time: ~4s (30 epochs, CPU)
- Memory: <1 GB
- GPU optional (model is small)

## File Structure
```
models/
├─ hormonet_baseline.pt    # Trained weights
└─ scaler.pkl              # Feature normalization

reports/
├─ training_metrics.md     # Full training report
└─ confusion_matrix.png    # Visual evaluation

data/processed/
├─ X_train.npy, y_train.npy
├─ X_val.npy, y_val.npy
└─ X_test.npy, y_test.npy
```

## Next Steps

1. **Integrate Real Labels**: Replace synthetic labels with actual interaction data
2. **Hyperparameter Tuning**: Optimize learning rate, architecture, dropout
3. **Add Drug Features**: Encode SMILES structures
4. **Cross-Validation**: Implement k-fold CV for robust evaluation
5. **Model Improvements**: Try deeper networks, attention mechanisms

## Notes

⚠️ **Current implementation uses synthetic random labels for pipeline testing**

Before production:
- Obtain real ESR-target interaction labels
- Retrain with actual biological data
- Validate on independent test set
- Consider class imbalance if present




















