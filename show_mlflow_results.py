#!/usr/bin/env python3
"""
Comprehensive MLflow Results Viewer
"""

import mlflow
import pandas as pd
from pathlib import Path
from datetime import datetime

def show_mlflow_results():
    """Display comprehensive MLflow results."""
    
    print("=" * 80)
    print("MLFLOW RESULTS SUMMARY - ToxiGAN Drug-Receptor Binding Pipeline")
    print("=" * 80)
    
    # Set tracking URI
    mlflow.set_tracking_uri('file:./mlruns')
    print(f"\n[OK] Tracking URI: {mlflow.get_tracking_uri()}")
    
    # Get all experiments
    experiments = mlflow.search_experiments()
    print(f"\nTotal Experiments: {len(experiments)}")
    
    # Show each experiment
    for exp in experiments:
        print("\n" + "=" * 80)
        print(f"EXPERIMENT: {exp.name}")
        print("=" * 80)
        print(f"  Experiment ID: {exp.experiment_id}")
        print(f"  Artifact Location: {exp.artifact_location}")
        print(f"  Lifecycle Stage: {exp.lifecycle_stage}")
        
        # Get runs for this experiment
        runs = mlflow.search_runs(experiment_ids=[exp.experiment_id])
        print(f"\n  Total Runs: {len(runs)}")
        
        if len(runs) > 0:
            # Sort by start time (most recent first)
            runs = runs.sort_values('start_time', ascending=False)
            
            print(f"\n  Latest {min(5, len(runs))} Runs:")
            print("-" * 80)
            
            for idx, run in runs.head(5).iterrows():
                print(f"\n  Run #{idx + 1}:")
                print(f"    Run ID: {run['run_id']}")
                print(f"    Run Name: {run.get('tags.mlflow.runName', 'N/A')}")
                
                # Show start time
                if 'start_time' in run and pd.notna(run['start_time']):
                    start_time = pd.to_datetime(run['start_time'], unit='ms')
                    print(f"    Start Time: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
                
                # Show status
                status = run.get('status', 'N/A')
                print(f"    Status: {status}")
                
                # Show key metrics
                metrics = [k for k in run.keys() if k.startswith('metrics.')]
                if metrics:
                    print(f"    Metrics ({len(metrics)} tracked):")
                    
                    # Show key metrics
                    key_metrics = ['final_train_loss', 'final_val_loss', 'final_train_r2', 
                                  'final_val_r2', 'best_val_loss', 'train_loss', 'val_loss']
                    
                    for metric_key in key_metrics:
                        metric_col = f'metrics.{metric_key}'
                        if metric_col in run and pd.notna(run[metric_col]):
                            value = run[metric_col]
                            if isinstance(value, (int, float)):
                                print(f"      {metric_key}: {value:.4f}")
                    
                    # Show epoch metrics if available
                    epoch_metrics = [m for m in metrics if 'epoch' in m.lower() or 'step' in m.lower()]
                    if epoch_metrics:
                        print(f"      (Also {len(epoch_metrics)} epoch-level metrics)")
                
                # Show key parameters
                params = [k for k in run.keys() if k.startswith('params.')]
                if params:
                    important_params = ['learning_rate', 'batch_size', 'epochs', 'optimizer', 
                                      'scheduler', 'device', 'seed']
                    print(f"    Parameters ({len(params)} tracked):")
                    
                    for param_key in important_params:
                        param_col = f'params.{param_key}'
                        if param_col in run and pd.notna(run[param_col]):
                            print(f"      {param_key}: {run[param_col]}")
                
                # Show artifacts
                artifacts = run.get('artifact_uri', '')
                if artifacts:
                    print(f"    Artifacts: Available")
                
                print("-" * 80)
            
            # Summary statistics
            print(f"\n  Summary Statistics:")
            
            # Best validation loss
            val_loss_cols = [c for c in runs.columns if 'val_loss' in c and c.startswith('metrics.')]
            if val_loss_cols:
                best_val_loss = None
                best_run = None
                for col in val_loss_cols:
                    valid_losses = runs[col].dropna()
                    if len(valid_losses) > 0:
                        min_loss = valid_losses.min()
                        if best_val_loss is None or min_loss < best_val_loss:
                            best_val_loss = min_loss
                            best_run = runs[runs[col] == min_loss].iloc[0]
                
                if best_val_loss is not None:
                    print(f"    Best Validation Loss: {best_val_loss:.4f}")
                    print(f"    Best Run: {best_run.get('tags.mlflow.runName', best_run['run_id'])}")
            
            # Best R²
            r2_cols = [c for c in runs.columns if 'r2' in c.lower() and c.startswith('metrics.')]
            if r2_cols:
                best_r2 = None
                best_r2_run = None
                for col in r2_cols:
                    valid_r2 = runs[col].dropna()
                    if len(valid_r2) > 0:
                        max_r2 = valid_r2.max()
                        if best_r2 is None or max_r2 > best_r2:
                            best_r2 = max_r2
                            best_r2_run = runs[runs[col] == max_r2].iloc[0]
                
                if best_r2 is not None:
                    print(f"    Best R² Score: {best_r2:.4f}")
                    print(f"    Best R² Run: {best_r2_run.get('tags.mlflow.runName', best_r2_run['run_id'])}")
    
    # Overall summary
    print("\n" + "=" * 80)
    print("OVERALL SUMMARY")
    print("=" * 80)
    
    total_runs = sum(len(mlflow.search_runs(experiment_ids=[exp.experiment_id])) 
                     for exp in experiments)
    print(f"[OK] Total Experiments: {len(experiments)}")
    print(f"[OK] Total Runs: {total_runs}")
    print(f"[OK] Tracking URI: {mlflow.get_tracking_uri()}")
    
    print("\n" + "=" * 80)
    print("NEXT STEPS")
    print("=" * 80)
    print("1. View in MLflow UI:")
    print("   mlflow ui --host 0.0.0.0 --port 5000")
    print("   Then open: http://localhost:5000")
    print("\n2. Compare runs and select best hyperparameters")
    print("3. Use best parameters for full training")
    print("=" * 80)

if __name__ == '__main__':
    try:
        show_mlflow_results()
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

