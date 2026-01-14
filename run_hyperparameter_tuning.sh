#!/bin/bash

# Hyperparameter Tuning Script with Optuna and MLflow

echo "Starting Hyperparameter Tuning for ToxiGAN..."

# Source MLflow environment
if [ -f "mlflow.env" ]; then
    source mlflow.env
    echo "Loaded MLflow configuration"
else
    echo "Warning: mlflow.env not found. Using default settings."
    export MLFLOW_TRACKING_URI="file:./mlruns"
fi

# Set experiment name
EXPERIMENT_NAME="ToxiGAN_Hyperparameter_Tuning_$(date +%Y%m%d)"
STUDY_NAME="toxigan_tuning_$(date +%Y%m%d_%H%M%S)"

echo "Experiment: $EXPERIMENT_NAME"
echo "Study: $STUDY_NAME"

# Create Optuna database
OPTUNA_DB="sqlite:///optuna_studies/optuna_${STUDY_NAME}.db"
echo "Optuna database: $OPTUNA_DB"

# Run hyperparameter tuning
python -m src.hyperparameter_tuning \
    --prot_dir outputs/protein_step \
    --lig_dir outputs/ligand_step \
    --dataset_dir outputs/dataset_step \
    --n_trials 50 \
    --study_name "$STUDY_NAME" \
    --storage "$OPTUNA_DB" \
    --device auto \
    --seed 42 \
    --experiment_name "$EXPERIMENT_NAME"

echo "Hyperparameter tuning completed!"
echo ""
echo "To view results:"
echo "  1. MLflow UI: mlflow ui --host 0.0.0.0 --port 5000"
echo "  2. Optuna Dashboard: optuna-dashboard $OPTUNA_DB --host 0.0.0.0 --port 8080"
echo ""
echo "URLs:"
echo "  MLflow: http://localhost:5000"
echo "  Optuna: http://localhost:8080"


