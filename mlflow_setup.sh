#!/bin/bash

# MLflow Setup Script for ToxiGAN Pipeline

echo "Setting up MLflow for ToxiGAN Drug-Receptor Binding Pipeline..."

# Install MLflow dependencies
echo "Installing MLflow dependencies..."
pip install -r requirements_mlflow.txt

# Create MLflow directories
echo "Creating MLflow directories..."
mkdir -p mlruns
mkdir -p mlflow_artifacts
mkdir -p optuna_studies

# Set environment variables
export MLFLOW_TRACKING_URI="file:./mlruns"
export MLFLOW_DEFAULT_ARTIFACT_ROOT="./mlflow_artifacts"

# Create MLflow configuration file
cat > mlflow.env << EOF
# MLflow Configuration
MLFLOW_TRACKING_URI=file:./mlruns
MLFLOW_DEFAULT_ARTIFACT_ROOT=./mlflow_artifacts
MLFLOW_EXPERIMENT_NAME=ToxiGAN_Drug_Receptor_Binding
EOF

echo "MLflow setup completed!"
echo ""
echo "To start MLflow UI, run:"
echo "  mlflow ui --host 0.0.0.0 --port 5000"
echo ""
echo "To use MLflow in your scripts, source the environment:"
echo "  source mlflow.env"
echo ""
echo "MLflow tracking URI: $MLFLOW_TRACKING_URI"


