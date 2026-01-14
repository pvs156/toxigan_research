# 🚀 HormoNet Training Pipeline - Quick Start

## Installation

```bash
# Install dependencies
pip install -r requirements.txt
```

## Stage 1A: Protein Feature Encoding

```bash
# Encode proteins from FASTA (245 unique proteins)
python -m src.features.protein_features
```

**Output:** `data/interim/protein_features.parquet` (245 rows, 54 columns)

## Stage 1B: Pairwise Feature Assembly

```bash
# Create receptor-target pairs (1,516 pairs)
python -m src.assembly.pairwise_features
```

**Output:** `data/interim/pair_features.parquet` (1,516 rows, 107 columns)

## Stage 1C: Model Training

### Full Pipeline

```bash
# 1. Prepare data (70/15/15 split)
python -m src.training.prepare_data

# 2. Train model (30 epochs, ~4 seconds)
python -m src.training.train --epochs 30

# 3. Evaluate on test set
python -m src.training.evaluate
```

### Quick Test (5 epochs)

```bash
python -m src.training.train --epochs 5
python -m src.training.evaluate
```

### Custom Training

```bash
# Adjust hyperparameters
python -m src.training.train --epochs 50 --batch-size 64 --lr 0.0005
```

## Using the Trained Model

### Load Model

```python
import torch
from src.training.model import HormoNetBaseline

model = HormoNetBaseline(input_dim=102)
model.load_state_dict(torch.load('models/hormonet_baseline.pt'))
model.eval()
```

### Make Predictions

```python
import numpy as np

# Load test data
X_test = np.load('data/processed/X_test.npy')

# Predict
with torch.no_grad():
    X_tensor = torch.FloatTensor(X_test)
    probabilities = model(X_tensor).numpy().flatten()
    predictions = (probabilities > 0.5).astype(int)

print(f"Predictions: {predictions[:10]}")
print(f"Probabilities: {probabilities[:10]}")
```

### Load with Scaler

```python
import pickle
import pandas as pd

# Load scaler
with open('models/scaler.pkl', 'rb') as f:
    scaler = pickle.load(f)

# Load new pairwise features
new_pairs = pd.read_parquet('data/interim/pair_features.parquet')
feature_cols = [c for c in new_pairs.columns if c.startswith('rec_') or c.startswith('tar_')]
X_new = new_pairs[feature_cols].values

# Standardize and predict
X_new_scaled = scaler.transform(X_new)
with torch.no_grad():
    probs = model(torch.FloatTensor(X_new_scaled)).numpy().flatten()
```

## Outputs

### Data Files
- `data/interim/protein_features.parquet` - Encoded proteins
- `data/interim/pair_features.parquet` - Pairwise features
- `data/processed/X_train.npy`, `y_train.npy`, etc. - Train/val/test splits

### Model Files
- `models/hormonet_baseline.pt` - Trained weights (21,505 params)
- `models/scaler.pkl` - Feature standardization

### Reports
- `reports/training_metrics.md` - Full training report
- `reports/confusion_matrix.png` - Test set confusion matrix
- `data/interim/feature_report.md` - Protein feature QC
- `data/interim/pair_summary.md` - Pairwise feature stats

## Validation

```bash
# Verify all components
python -c "
import os
required = [
    'data/interim/protein_features.parquet',
    'data/interim/pair_features.parquet',
    'models/hormonet_baseline.pt',
    'models/scaler.pkl',
    'reports/training_metrics.md'
]
missing = [f for f in required if not os.path.exists(f)]
if not missing:
    print('[OK] All files present!')
else:
    print('[ERROR] Missing:', missing)
"
```

## Schema Validation

```bash
# Validate SMILES data
python -m src.io.schema_checks
```

## Common Issues

### Import Errors
```bash
# Ensure you're in project root
cd /path/to/toxigan

# Install missing packages
pip install torch scikit-learn matplotlib seaborn
```

### CUDA/GPU
```python
# Training automatically uses GPU if available
# To force CPU:
device = torch.device('cpu')
```

### Memory Issues
```bash
# Reduce batch size
python -m src.training.train --batch-size 16
```

## Performance Expectations

### Current (Synthetic Labels)
- Test Accuracy: ~45-55%
- Test AUC: ~0.45-0.55
- Training time: ~4 seconds (30 epochs, CPU)

### With Real Labels (Expected)
- Test Accuracy: 70-85%
- Test AUC: 0.75-0.90

## Next Steps

1. **Replace synthetic labels** with real interaction data
2. **Retrain** the model: `python -m src.training.train`
3. **Tune hyperparameters** for optimal performance
4. **Add cross-validation** for robust evaluation

## Documentation

- `STAGE1_COMPLETE.md` - Full pipeline summary
- `data/interim/STAGE1A_SUMMARY.md` - Protein encoding details
- `data/interim/STAGE1B_SUMMARY.md` - Pairwise assembly details
- `data/interim/STAGE1C_SUMMARY.md` - Training details
- `docs/stage1*_spec.md` - Technical specifications

## Support

For issues or questions, refer to:
1. Training metrics: `reports/training_metrics.md`
2. Data QC: `data/interim/feature_report.md`
3. Summary docs: `data/interim/STAGE1*_SUMMARY.md`

---

**Ready to go!** 🎉 The complete pipeline is functional and waiting for real biological interaction data.




















