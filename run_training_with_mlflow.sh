#!/bin/bash

# Enhanced Training Script with MLflow Tracking

echo "Starting ToxiGAN Training with MLflow Tracking..."

# Source MLflow environment
if [ -f "mlflow.env" ]; then
    source mlflow.env
    echo "Loaded MLflow configuration"
else
    echo "Warning: mlflow.env not found. Using default settings."
    export MLFLOW_TRACKING_URI="file:./mlruns"
fi

# Set experiment name
EXPERIMENT_NAME="ToxiGAN_Training_$(date +%Y%m%d)"
RUN_NAME="training_run_$(date +%Y%m%d_%H%M%S)"

echo "Experiment: $EXPERIMENT_NAME"
echo "Run: $RUN_NAME"

# Run training with MLflow tracking
python -m src.run_training_mlflow \
    --prot_dir outputs/protein_step \
    --lig_dir outputs/ligand_step \
    --dataset_dir outputs/dataset_step \
    --epochs 80 \
    --batch_size 32 \
    --learning_rate 1e-3 \
    --optimizer adamw \
    --scheduler plateau \
    --early_stopping 10 \
    --device auto \
    --save_dir outputs/models \
    --log_dir outputs/training_logs \
    --seed 42 \
    --experiment_name "$EXPERIMENT_NAME" \
    --run_name "$RUN_NAME"

echo "Training completed!"
echo ""
echo "To view results in MLflow UI (Windows compatible):"
echo "  python start_mlflow_ui_windows.py"
echo "  OR"
echo "  python -m mlflow ui --host 127.0.0.1 --port 5000 --workers 1"
echo ""
echo "Then open: http://localhost:5000"

