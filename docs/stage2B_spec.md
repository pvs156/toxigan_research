# Stage 2B Specification: Multi-View Fusion & Retraining

## Overview
Integrate drug molecular embeddings (from Stage 2A) with receptor-target features (from Stage 1B) to train a multi-view HormoNet model capable of learning combined biochemical and structural representations.

## Objectives
1. Merge drug embeddings with pairwise protein features
2. Create unified 230-dimensional feature vectors
3. Train deeper neural network for multi-modal learning
4. Evaluate improvement over protein-only baseline

## Components

### 1. Feature Merging (`merge_drug_features.py`)

**Input:**
- `pair_features.parquet` (1,516 × 107) - Protein features
- `drug_embeddings.parquet` (5 × 129) - Drug embeddings

**Process:**
1. Load both datasets
2. Merge on Drug column (many-to-one)
3. Rename embedding columns with 'drug_' prefix
4. Validate no missing values

**Output:**
- `pair_features_with_drugs.parquet` (1,516 × 235)
- 230 feature dimensions + 5 metadata columns

**Usage:**
```bash
python -m src.assembly.merge_drug_features
```

### 2. Data Preparation (`prepare_data_multiview.py`)

**Process:**
1. Extract 230 feature columns
2. Generate synthetic labels (replace with real labels)
3. Standardize features (StandardScaler)
4. Split 70/15/15 (train/val/test)

**Output:**
- `X_train_multiview.npy` (1,061 × 230)
- `X_val_multiview.npy` (227 × 230)
- `X_test_multiview.npy` (228 × 230)
- `y_train_multiview.npy`, `y_val_multiview.npy`, `y_test_multiview.npy`
- `scaler_multiview.pkl`

**Usage:**
```bash
python -m src.training.prepare_data_multiview
```

### 3. Multi-View Model (`model_multiview.py`)

#### HormoNetMultiView

```python
class HormoNetMultiView(nn.Module):
    def __init__(self, input_dim=230, hidden_dims=[256, 128, 64], dropout=0.3):
        # Input (230) → Linear(256) → ReLU → Dropout
        #            → Linear(128) → ReLU → Dropout
        #            → Linear(64) → ReLU → Dropout
        #            → Linear(1) → Sigmoid
```

**Specifications:**
- Input: 230 dimensions
- Parameters: ~100K
- Architecture: 4-layer MLP
- Dropout: 0.3
- Output: Binary probability

#### HormoNetMultiViewDeeper (Alternative)

- Separate encoders for each modality
- Receptor: 51 → 128
- Target: 51 → 128
- Drug: 128 → 128
- Fusion: Concatenate → 64 → 1

### 4. Training (`train_multiview.py`)

**Configuration:**
- Epochs: 30 (default)
- Batch size: 32
- Learning rate: 0.001 (Adam)
- Loss: Binary Cross-Entropy
- Metrics: Loss, Accuracy, AUC

**Usage:**
```bash
python -m src.training.train_multiview --epochs 30 --batch-size 32
```

**Output:**
- `hormonet_multiview.pt` (trained weights)
- `training_metrics_multiview.md` (full report)

### 5. Evaluation (`evaluate_multiview.py`)

**Metrics:**
- Accuracy, Precision, Recall, F1 Score, AUC
- Confusion matrix (visual + numeric)

**Usage:**
```bash
python -m src.training.evaluate_multiview
```

**Output:**
- `confusion_matrix_multiview.png`
- Updated `training_metrics_multiview.md`

## Expected Results

### With Synthetic Labels (Current)

| Metric | Train | Val | Test |
|--------|-------|-----|------|
| Accuracy | ~58% | ~57% | ~45% |
| AUC | ~0.61 | ~0.59 | ~0.44 |

Near-random performance expected with synthetic labels.

### With Real Labels (Expected)

| Metric | Target |
|--------|--------|
| Test Accuracy | 75-85% |
| Test AUC | 0.78-0.88 |
| Precision | 70-80% |
| Recall | 70-80% |

Significant improvement over protein-only baseline.

## Acceptance Criteria

### Data Merge ✅
- [x] 1,516 rows with 230 feature columns
- [x] No missing values
- [x] Drug embeddings prefixed with 'drug_'

### Model Architecture ✅
- [x] Input dimension: 230
- [x] Parameters: 80K-120K
- [x] Trains without errors
- [x] Saves best model

### Training ✅
- [x] Standardization verified (mean ≈ 0)
- [x] Train/val/test split (70/15/15)
- [x] Best model saved based on val AUC
- [x] Training report generated

### Evaluation ✅
- [x] All metrics computed
- [x] Confusion matrix generated
- [x] Performance documented
- [x] Comparison with baseline included

## Model Comparison

| Feature | Baseline | Multi-View |
|---------|----------|------------|
| Input dims | 102 | 230 |
| Parameters | 21,505 | 100,353 |
| Architecture | 3-layer | 4-layer |
| Modalities | Protein only | Protein + Drug |

## Usage Examples

### Complete Pipeline

```bash
# Merge features
python -m src.assembly.merge_drug_features

# Prepare data
python -m src.training.prepare_data_multiview

# Train
python -m src.training.train_multiview --epochs 30

# Evaluate
python -m src.training.evaluate_multiview
```

### Load and Predict

```python
import torch
import numpy as np
from src.training.model_multiview import HormoNetMultiView

# Load model
model = HormoNetMultiView(input_dim=230)
model.load_state_dict(torch.load('models/hormonet_multiview.pt'))
model.eval()

# Predict
X_new = np.load('data/processed/X_test_multiview.npy')
with torch.no_grad():
    probs = model(torch.FloatTensor(X_new)).numpy()
```

## Next Steps

1. **Integrate Real Labels:**
   - Obtain ESR-target interaction annotations
   - Replace synthetic labels in data preparation
   - Retrain multi-view model

2. **Hyperparameter Tuning:**
   - Grid search for learning rate, dropout, architecture
   - Cross-validation for robust evaluation
   - Early stopping with patience

3. **Model Enhancements:**
   - Attention mechanisms for interpretability
   - Drug-protein co-attention layers
   - Ensemble multiple models

4. **Analysis:**
   - Feature importance (SHAP values)
   - Drug-specific interaction patterns
   - Error analysis

## Technical Notes

**Dependencies:** No new packages required

**Compute:**
- Training: ~5s (30 epochs, CPU)
- Memory: <2 GB
- Model size: ~400 KB

**Files Created:**
- Source: 5 Python modules
- Data: 6 numpy arrays + 1 parquet
- Models: 1 .pt + 1 .pkl
- Reports: 2 markdown + 1 PNG

## References

- Multi-modal learning for drug-target prediction
- Graph Neural Networks for molecular representation
- Deep learning for protein sequence analysis
- Hormone-drug interaction prediction




















