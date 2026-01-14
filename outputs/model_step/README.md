# Stage 4: Model Training

## Purpose
Train a hybrid Graph Neural Network model for drug-receptor binding affinity prediction.

## Inputs
- **Dataset**: `outputs/dataset_step/samples.parquet` with train/val/test splits
- **Protein features**: ESM-2 embeddings from Stage 1
- **Ligand features**: 3D molecular graphs from Stage 2

## Outputs
- `best_model.pt`: Best model checkpoint (lowest validation loss)
- `final_model.pt`: Final model state after training
- `training_curves.png`: Loss and metric curves during training
- `training_history.json`: Complete training metrics and configuration
- `run_log.txt`: Detailed training log

## Model Architecture

### Hybrid Design
- **Ligand Branch**: 3D molecular graph → GNN encoder → ligand representation
- **Protein Branch**: ESM-2 embedding → MLP → protein representation
- **Fusion**: Concatenation → regression head → binding affinity (pAff)

### GNN Options
1. **SchNet**: Continuous-filter convolutional neural network
   - Good for 3D molecular structures
   - Handles variable-size molecules well
   - Default choice for this pipeline

2. **DimeNet++**: Directional message passing
   - More sophisticated 3D geometry handling
   - Higher computational cost
   - Better for complex molecular interactions

### Architecture Details
```
Ligand: [Graph] → GNN(128) → [128-D vector]
Protein: [320-D ESM-2] → MLP(256→128) → [128-D vector]
Fusion: [256-D concat] → MLP(256→128→1) → [pAff prediction]
```

## Training Features
- **Loss**: Mean Squared Error (MSE) with optional Huber/MAE alternatives
- **Optimizer**: Adam with learning rate scheduling
- **Early stopping**: Prevents overfitting with patience-based stopping
- **Metrics**: RMSE, MAE, Pearson/Spearman correlations
- **Scaffold splits**: Ensures no data leakage between train/val/test

## Expected Runtime
- **Small dataset** (< 1000 samples): 10-30 minutes
- **Medium dataset** (1000-10000 samples): 1-4 hours
- **Large dataset** (10000+ samples): 4-12 hours

Runtime depends on:
- Dataset size
- GNN complexity (SchNet vs DimeNet++)
- Batch size and epochs
- GPU availability

## Performance Targets
Based on typical binding affinity prediction benchmarks:
- **Good**: RMSE < 1.5, Pearson R > 0.6
- **Excellent**: RMSE < 1.0, Pearson R > 0.8
- **State-of-art**: RMSE < 0.8, Pearson R > 0.9

## Training Monitoring
The training process tracks:
- **Loss curves**: Training vs validation loss over epochs
- **RMSE curves**: Root mean squared error progression
- **Correlation curves**: Pearson and Spearman correlations
- **Learning rate**: Automatic reduction on plateau

## Usage
```bash
bash run_step4.sh
```

Or directly:
```bash
python src/run_step4.py \
    --dataset-dir outputs/dataset_step \
    --gnn-type schnet \
    --batch-size 32 \
    --learning-rate 1e-4 \
    --max-epochs 100
```

## Hyperparameter Options
- `--gnn-type`: "schnet" or "dimenet"
- `--batch-size`: Batch size (default: 32)
- `--learning-rate`: Learning rate (default: 1e-4)
- `--max-epochs`: Maximum training epochs (default: 100)
- `--patience`: Early stopping patience (default: 10)
- `--device`: "cpu", "cuda", or "auto"

## Dependencies
See `requirements_step4.txt` for complete list. Key dependencies:
- PyTorch >= 2.0.0
- PyTorch Geometric >= 2.3.0
- Matplotlib for plotting
- Scipy for statistics
- Scikit-learn for metrics

## Troubleshooting
- **CUDA out of memory**: Reduce batch size or use CPU
- **Slow training**: Ensure GPU is available and properly configured
- **Poor convergence**: Try different learning rates or GNN architectures
- **Overfitting**: Increase dropout or reduce model complexity












