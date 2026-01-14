#!/usr/bin/env python3
"""
MLflow Configuration and Utilities for ToxiGAN Pipeline
"""

import os
import mlflow
import mlflow.pytorch
import mlflow.sklearn
from pathlib import Path
from typing import Dict, Any, Optional, Union
import json
import torch
import numpy as np
from datetime import datetime
import logging

# MLflow Configuration
MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "file:./mlruns")
EXPERIMENT_NAME = "ToxiGAN_Drug_Receptor_Binding"

def setup_mlflow(experiment_name: str = EXPERIMENT_NAME, tracking_uri: str = MLFLOW_TRACKING_URI):
    """Initialize MLflow tracking."""
    mlflow.set_tracking_uri(tracking_uri)
    
    # Create or get experiment
    try:
        experiment_id = mlflow.create_experiment(experiment_name)
    except mlflow.exceptions.MlflowException:
        experiment = mlflow.get_experiment_by_name(experiment_name)
        experiment_id = experiment.experiment_id
    
    mlflow.set_experiment(experiment_name)
    return experiment_id

class MLflowTracker:
    """MLflow tracking wrapper for ToxiGAN experiments."""
    
    def __init__(self, experiment_name: str = EXPERIMENT_NAME, run_name: Optional[str] = None):
        self.experiment_name = experiment_name
        self.experiment_id = setup_mlflow(experiment_name)
        self.run_name = run_name or f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.run = None
        
    def start_run(self, run_name: Optional[str] = None, nested: bool = False):
        """Start MLflow run."""
        if run_name:
            self.run_name = run_name
        
        self.run = mlflow.start_run(
            run_name=self.run_name,
            nested=nested
        )
        return self.run
    
    def end_run(self):
        """End MLflow run."""
        if self.run:
            mlflow.end_run()
            self.run = None
    
    def log_params(self, params: Dict[str, Any]):
        """Log parameters."""
        for key, value in params.items():
            mlflow.log_param(key, value)
    
    def log_metrics(self, metrics: Dict[str, Union[float, int]], step: Optional[int] = None):
        """Log metrics."""
        for key, value in metrics.items():
            mlflow.log_metric(key, value, step=step)
    
    def log_artifact(self, local_path: Union[str, Path], artifact_path: Optional[str] = None):
        """Log artifact."""
        mlflow.log_artifact(str(local_path), artifact_path)
    
    def log_artifacts(self, local_dir: Union[str, Path], artifact_path: Optional[str] = None):
        """Log directory of artifacts."""
        mlflow.log_artifacts(str(local_dir), artifact_path)
    
    def log_model(self, model, artifact_path: str, **kwargs):
        """Log PyTorch model."""
        mlflow.pytorch.log_model(model, artifact_path, **kwargs)
    
    def log_dict(self, dictionary: Dict[str, Any], filename: str):
        """Log dictionary as JSON artifact."""
        temp_file = Path(f"temp_{filename}")
        with open(temp_file, 'w') as f:
            json.dump(dictionary, f, indent=2, default=str)
        self.log_artifact(temp_file)
        temp_file.unlink()  # Clean up temp file
    
    def log_stage_completion(self, stage_name: str, stage_metrics: Dict[str, Any]):
        """Log completion of a pipeline stage."""
        # Log stage completion time
        mlflow.log_param(f"{stage_name}_completed_at", datetime.now().isoformat())
        
        # Log stage-specific metrics
        for key, value in stage_metrics.items():
            if isinstance(value, (int, float)):
                mlflow.log_metric(f"{stage_name}_{key}", value)
            else:
                mlflow.log_param(f"{stage_name}_{key}", str(value))

def log_training_epoch(epoch: int, train_loss: float, val_loss: float, 
                      train_metrics: Dict[str, float], val_metrics: Dict[str, float],
                      learning_rate: float):
    """Log training epoch metrics."""
    mlflow.log_metrics({
        "train_loss": train_loss,
        "val_loss": val_loss,
        "learning_rate": learning_rate
    }, step=epoch)
    
    # Log training metrics
    for key, value in train_metrics.items():
        mlflow.log_metric(f"train_{key}", value, step=epoch)
    
    # Log validation metrics
    for key, value in val_metrics.items():
        mlflow.log_metric(f"val_{key}", value, step=epoch)

def log_hyperparameters(config: Dict[str, Any]):
    """Log hyperparameters from config."""
    flattened = {}
    
    def flatten_dict(d, parent_key='', sep='_'):
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                flatten_dict(v, new_key, sep=sep)
            else:
                flattened[new_key] = v
    
    flatten_dict(config)
    mlflow.log_params(flattened)

def log_dataset_info(dataset_path: Union[str, Path], dataset_type: str):
    """Log dataset information."""
    dataset_path = Path(dataset_path)
    
    if dataset_path.exists():
        # Log dataset size
        if dataset_path.is_file():
            size_mb = dataset_path.stat().st_size / (1024 * 1024)
            mlflow.log_param(f"{dataset_type}_size_mb", round(size_mb, 2))
        
        # Log dataset path
        mlflow.log_param(f"{dataset_type}_path", str(dataset_path))
        
        # Log as artifact if small enough
        if dataset_path.is_file() and dataset_path.stat().st_size < 100 * 1024 * 1024:  # < 100MB
            mlflow.log_artifact(str(dataset_path), f"datasets/{dataset_type}")

def create_experiment_config(stage: str, **kwargs) -> Dict[str, Any]:
    """Create standardized experiment configuration."""
    config = {
        "experiment_info": {
            "stage": stage,
            "timestamp": datetime.now().isoformat(),
            "pipeline": "ToxiGAN_Drug_Receptor_Binding"
        },
        "environment": {
            "python_version": f"{os.sys.version_info.major}.{os.sys.version_info.minor}.{os.sys.version_info.micro}",
            "torch_version": torch.__version__,
            "cuda_available": torch.cuda.is_available(),
            "device_count": torch.cuda.device_count() if torch.cuda.is_available() else 0
        }
    }
    
    # Add stage-specific config
    config.update(kwargs)
    
    return config

# Context manager for MLflow runs
class MLflowRun:
    """Context manager for MLflow runs."""
    
    def __init__(self, run_name: str, experiment_name: str = EXPERIMENT_NAME):
        self.run_name = run_name
        self.experiment_name = experiment_name
        self.tracker = MLflowTracker(experiment_name)
    
    def __enter__(self):
        self.tracker.start_run(self.run_name)
        return self.tracker
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            # Log error information
            mlflow.log_param("error_type", str(exc_type.__name__))
            mlflow.log_param("error_message", str(exc_val))
            mlflow.set_tag("status", "FAILED")
        else:
            mlflow.set_tag("status", "SUCCESS")
        
        self.tracker.end_run()

# Utility functions
def get_or_create_experiment(name: str) -> str:
    """Get or create MLflow experiment."""
    try:
        experiment_id = mlflow.create_experiment(name)
    except mlflow.exceptions.MlflowException:
        experiment = mlflow.get_experiment_by_name(name)
        experiment_id = experiment.experiment_id
    return experiment_id

def log_code_version():
    """Log git commit hash if available."""
    try:
        import subprocess
        commit_hash = subprocess.check_output(['git', 'rev-parse', 'HEAD']).decode('ascii').strip()
        mlflow.log_param("git_commit", commit_hash)
    except:
        mlflow.log_param("git_commit", "unknown")

def setup_logging():
    """Setup logging for MLflow integration."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Reduce MLflow logging verbosity
    logging.getLogger("mlflow").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)


