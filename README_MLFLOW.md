# MLflow Integration for ToxiGAN Pipeline

This document describes the MLflow integration for tracking experiments, hyperparameter tuning, and model lifecycle management in the ToxiGAN drug-receptor binding prediction pipeline.

## Overview

MLflow provides comprehensive experiment tracking, model versioning, and deployment capabilities for our machine learning pipeline. This integration captures:

- **Experiment Tracking**: All training runs, hyperparameters, and metrics
- **Model Registry**: Versioned models with metadata and lineage
- **Artifact Storage**: Plots, datasets, and model checkpoints
- **Hyperparameter Tuning**: Optuna integration for automated optimization
- **Lifecycle Management**: From data processing to model deployment

## Quick Start

### 1. Setup MLflow

```bash
# Install dependencies
pip install -r requirements_mlflow.txt

# Setup MLflow environment
bash mlflow_setup.sh

# Start MLflow UI (Windows compatible)
python start_mlflow_ui_windows.py
# OR
python -m mlflow ui --host 127.0.0.1 --port 5000 --workers 1
```

### 2. Training with MLflow

```bash
# Enhanced training with full MLflow tracking
bash run_training_with_mlflow.sh

# Or run directly
python -m src.run_training_mlflow \
    --epochs 80 \
    --batch_size 32 \
    --learning_rate 1e-3 \
    --experiment_name "ToxiGAN_Training" \
    --run_name "my_experiment"
```

### 3. Hyperparameter Tuning

```bash
# Run automated hyperparameter optimization
bash run_hyperparameter_tuning.sh

# Or run directly
python -m src.hyperparameter_tuning \
    --n_trials 50 \
    --experiment_name "ToxiGAN_Hyperparameter_Tuning"
```

### 4. Model Evaluation

```bash
# Evaluate model with comprehensive metrics
python -m src.mlflow_evaluation \
    --model_path outputs/models/best_model.pt \
    --test_index outputs/dataset_step/index_test.parquet \
    --prot_manifest outputs/protein_step/protein_manifest.parquet \
    --lig_manifest outputs/ligand_step/ligand_manifest.parquet
```

## Features

### 🔬 Experiment Tracking

**What's Tracked:**
- Hyperparameters (learning rate, batch size, architecture, etc.)
- Metrics (loss, RMSE, MAE, R², Spearman correlation)
- System info (Python version, PyTorch version, CUDA availability)
- Git commit hash (if available)
- Training duration and resource usage

**Automatic Logging:**
- Training/validation curves
- Learning rate schedules
- Model checkpoints
- Dataset information
- Error handling and failure tracking

### 📊 Comprehensive Metrics

**Training Metrics:**
- Loss curves (train/validation)
- Performance metrics per epoch
- Learning rate tracking
- Early stopping information

**Evaluation Metrics:**
- RMSE, MAE, R²
- Spearman and Pearson correlations
- Prediction accuracy within thresholds
- Residual analysis
- Distribution comparisons

### 🎯 Hyperparameter Optimization

**Optuna Integration:**
- Automated hyperparameter search
- Pruning of unpromising trials
- Multi-objective optimization support
- Parallel trial execution
- Study persistence and resumption

**Searchable Parameters:**
- Model architecture (hidden dimensions, dropout)
- Training parameters (learning rate, batch size, optimizer)
- Regularization (weight decay, dropout rates)
- Scheduler settings (patience, factor)

### 📈 Visualization and Analysis

**Automatic Plots:**
- Training curves (loss, metrics)
- Learning rate schedules
- Prediction scatter plots
- Residual analysis
- Error distributions
- Correlation matrices

**Interactive Dashboards:**
- MLflow UI for experiment comparison
- Optuna dashboard for hyperparameter analysis
- Custom plots and metrics visualization

## File Structure

```
├── src/
│   ├── mlflow_config.py           # MLflow configuration and utilities
│   ├── run_training_mlflow.py     # Enhanced training with MLflow
│   ├── hyperparameter_tuning.py   # Optuna + MLflow hyperparameter tuning
│   └── mlflow_evaluation.py       # Model evaluation with MLflow
├── requirements_mlflow.txt         # MLflow dependencies
├── mlflow_setup.sh                # Setup script
├── run_training_with_mlflow.sh    # Training script
├── run_hyperparameter_tuning.sh   # Hyperparameter tuning script
├── mlruns/                        # MLflow tracking data
├── mlflow_artifacts/              # Artifact storage
├── optuna_studies/                # Optuna study databases
└── README_MLFLOW.md               # This file
```

## Configuration

### Environment Variables

```bash
# MLflow tracking URI
export MLFLOW_TRACKING_URI="file:./mlruns"

# Default artifact root
export MLFLOW_DEFAULT_ARTIFACT_ROOT="./mlflow_artifacts"

# Experiment name
export MLFLOW_EXPERIMENT_NAME="ToxiGAN_Drug_Receptor_Binding"
```

### MLflow Configuration

The `src/mlflow_config.py` file provides:

- **MLflowTracker**: High-level tracking interface
- **MLflowRun**: Context manager for runs
- **Utility functions**: Parameter logging, artifact management
- **Error handling**: Automatic failure tracking

## Usage Examples

### Basic Training Run

```python
from src.mlflow_config import MLflowRun

with MLflowRun("my_training_run") as tracker:
    # Log hyperparameters
    tracker.log_params({
        "learning_rate": 0.001,
        "batch_size": 32,
        "epochs": 80
    })
    
    # Training loop
    for epoch in range(epochs):
        train_loss = train_epoch(model, train_loader)
        val_loss = validate_epoch(model, val_loader)
        
        # Log metrics
        tracker.log_metrics({
            "train_loss": train_loss,
            "val_loss": val_loss
        }, step=epoch)
    
    # Log model
    tracker.log_model(model, "final_model")
```

### Hyperparameter Tuning

```python
import optuna
from src.hyperparameter_tuning import HyperparameterTuner

# Create tuner
tuner = HyperparameterTuner(data_config, device)

# Run optimization
study = tuner.tune(n_trials=50)

# Best parameters automatically logged to MLflow
print(f"Best params: {study.best_params}")
```

### Model Evaluation

```python
from src.mlflow_evaluation import evaluate_model_with_mlflow

# Comprehensive evaluation with MLflow tracking
results = evaluate_model_with_mlflow(
    model_path="outputs/models/best_model.pt",
    test_data_path="outputs/dataset_step/index_test.parquet",
    protein_manifest_path="outputs/protein_step/protein_manifest.parquet",
    ligand_manifest_path="outputs/ligand_step/ligand_manifest.parquet",
    output_dir="outputs/evaluation_mlflow"
)
```

## Advanced Features

### Model Registry

```python
import mlflow

# Register model
mlflow.register_model(
    model_uri="runs:/<run_id>/model",
    name="ToxiGAN_BindingModel"
)

# Load registered model
model = mlflow.pytorch.load_model("models:/ToxiGAN_BindingModel/1")
```

### Experiment Comparison

```python
import mlflow

# Search experiments
experiments = mlflow.search_runs(
    experiment_ids=["1", "2"],
    filter_string="metrics.val_r2 > 0.7",
    order_by=["metrics.val_loss ASC"]
)

# Compare top models
top_models = experiments.head(5)
```

### Custom Metrics

```python
# Log custom metrics
mlflow.log_metric("custom_score", custom_score)

# Log artifacts
mlflow.log_artifact("custom_plot.png")

# Log parameters
mlflow.log_param("custom_param", value)
```

## Best Practices

### 1. Naming Conventions

- **Experiments**: `ToxiGAN_<Stage>_<Date>` (e.g., `ToxiGAN_Training_20241102`)
- **Runs**: `<stage>_<timestamp>` (e.g., `training_20241102_143022`)
- **Models**: `ToxiGAN_BindingModel_<version>` (e.g., `ToxiGAN_BindingModel_v1.0`)

### 2. Tagging Strategy

```python
mlflow.set_tag("stage", "training")
mlflow.set_tag("model_type", "ImprovedBindingModel")
mlflow.set_tag("data_version", "v1.0")
mlflow.set_tag("status", "completed")
```

### 3. Artifact Organization

```
artifacts/
├── models/
│   ├── best_model.pt
│   └── last_model.pt
├── plots/
│   ├── training_curves.png
│   └── evaluation_plots.png
├── logs/
│   └── training_log.json
└── datasets/
    └── test_samples.parquet
```

### 4. Error Handling

```python
with MLflowRun("my_run") as tracker:
    try:
        # Training code
        pass
    except Exception as e:
        mlflow.log_param("error_type", type(e).__name__)
        mlflow.log_param("error_message", str(e))
        mlflow.set_tag("status", "failed")
        raise
```

## Monitoring and Alerts

### Performance Monitoring

```python
# Set performance thresholds
if val_r2 < 0.5:
    mlflow.set_tag("performance", "poor")
elif val_r2 > 0.8:
    mlflow.set_tag("performance", "excellent")
else:
    mlflow.set_tag("performance", "good")
```

### Resource Monitoring

```python
import psutil

# Log system resources
mlflow.log_metric("cpu_percent", psutil.cpu_percent())
mlflow.log_metric("memory_percent", psutil.virtual_memory().percent)
```

## Troubleshooting

### Common Issues

1. **MLflow UI not accessible**: Check firewall settings and use `--host 0.0.0.0`
2. **Artifact storage errors**: Ensure write permissions for artifact directories
3. **Database locks**: Use separate databases for concurrent experiments
4. **Memory issues**: Reduce batch size or use gradient accumulation

### Debugging

```python
# Enable debug logging
import logging
logging.getLogger("mlflow").setLevel(logging.DEBUG)

# Check MLflow configuration
print(f"Tracking URI: {mlflow.get_tracking_uri()}")
print(f"Artifact URI: {mlflow.get_artifact_uri()}")
```

## Integration with CI/CD

### Automated Testing

```bash
# Run tests with MLflow tracking
python -m pytest tests/ --mlflow-experiment="ToxiGAN_Testing"
```

### Model Deployment

```bash
# Deploy best model
mlflow models serve -m "models:/ToxiGAN_BindingModel/Production" -p 5001
```

## Conclusion

This MLflow integration provides comprehensive experiment tracking and model lifecycle management for the ToxiGAN pipeline. It enables:

- **Reproducible research** through detailed experiment logging
- **Efficient hyperparameter tuning** with automated optimization
- **Model comparison** and selection based on comprehensive metrics
- **Collaborative development** through shared experiment tracking
- **Production deployment** with model versioning and registry

For questions or issues, refer to the [MLflow documentation](https://mlflow.org/docs/latest/index.html) or create an issue in the project repository.

