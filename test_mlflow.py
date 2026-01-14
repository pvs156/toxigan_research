#!/usr/bin/env python3
"""
Quick MLflow Integration Test Script
"""

import sys
from pathlib import Path

def test_mlflow_setup():
    """Test MLflow installation and setup."""
    print("=" * 60)
    print("TEST 1: MLflow Setup")
    print("=" * 60)
    
    try:
        import mlflow
        import optuna
        print(f"✓ MLflow version: {mlflow.__version__}")
        print(f"✓ Optuna version: {optuna.__version__}")
        
        # Check tracking URI
        mlflow.set_tracking_uri('file:./mlruns')
        print(f"✓ Tracking URI: {mlflow.get_tracking_uri()}")
        
        # Check directories
        mlruns_dir = Path('mlruns')
        if mlruns_dir.exists():
            print(f"✓ MLflow directory exists: {mlruns_dir}")
        else:
            print(f"⚠ MLflow directory missing: {mlruns_dir}")
            mlruns_dir.mkdir(exist_ok=True)
            print(f"  Created: {mlruns_dir}")
        
        return True
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False

def test_mlflow_experiments():
    """Test MLflow experiments."""
    print("\n" + "=" * 60)
    print("TEST 2: MLflow Experiments")
    print("=" * 60)
    
    try:
        import mlflow
        import pandas as pd
        mlflow.set_tracking_uri('file:./mlruns')
        
        # Check existing experiments
        experiments = mlflow.search_experiments()
        print(f"✓ Found {len(experiments)} experiments")
        
        if len(experiments) > 0:
            for exp in experiments[:5]:  # Show first 5
                runs = mlflow.search_runs(experiment_ids=[exp.experiment_id])
                print(f"  - {exp.name}: {len(runs)} runs")
        
        # Check ToxiGAN_Training experiment
        exp = mlflow.get_experiment_by_name('ToxiGAN_Training')
        if exp:
            runs = mlflow.search_runs(experiment_ids=[exp.experiment_id])
            print(f"\n✓ 'ToxiGAN_Training' experiment found")
            print(f"  Experiment ID: {exp.experiment_id}")
            print(f"  Number of runs: {len(runs)}")
            
            if len(runs) > 0:
                latest = runs.iloc[0]
                print(f"  Latest run: {latest.get('tags.mlflow.runName', 'N/A')}")
                
                # Show metrics
                metrics = [k for k in latest.keys() if k.startswith('metrics.')]
                if metrics:
                    print(f"  Metrics tracked: {len(metrics)}")
                    for metric in metrics[:5]:  # Show first 5
                        if metric in latest and pd.notna(latest[metric]):
                            print(f"    - {metric}: {latest[metric]:.4f}")
        
        return True
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_mlflow_training():
    """Test if training script is available."""
    print("\n" + "=" * 60)
    print("TEST 3: Training Script Availability")
    print("=" * 60)
    
    training_script = Path('src/run_training_mlflow.py')
    if training_script.exists():
        print(f"✓ Training script found: {training_script}")
        
        # Check key imports
        try:
            sys.path.insert(0, str(Path('src').absolute()))
            from run_training_mlflow import ImprovedBindingModel
            print("✓ Training module imports successfully")
            return True
        except Exception as e:
            print(f"⚠ Training module import issue: {e}")
            return False
    else:
        print(f"✗ Training script not found: {training_script}")
        return False

def test_hyperparameter_tuning():
    """Test hyperparameter tuning script."""
    print("\n" + "=" * 60)
    print("TEST 4: Hyperparameter Tuning Script")
    print("=" * 60)
    
    tuning_script = Path('src/hyperparameter_tuning.py')
    if tuning_script.exists():
        print(f"✓ Tuning script found: {tuning_script}")
        return True
    else:
        print(f"✗ Tuning script not found: {tuning_script}")
        return False

def test_data_availability():
    """Test if required data files exist."""
    print("\n" + "=" * 60)
    print("TEST 5: Data Availability")
    print("=" * 60)
    
    required_files = {
        'Protein manifest': Path('outputs/protein_step/protein_manifest.parquet'),
        'Ligand manifest': Path('outputs/ligand_step/ligand_manifest.parquet'),
        'Samples': Path('outputs/dataset_step/samples.parquet'),
        'Train indices': Path('outputs/dataset_step/index_train.parquet'),
        'Val indices': Path('outputs/dataset_step/index_val.parquet'),
    }
    
    all_exist = True
    for name, path in required_files.items():
        if path.exists():
            print(f"✓ {name}: {path}")
        else:
            print(f"✗ {name}: {path} (MISSING)")
            all_exist = False
    
    return all_exist

def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("MLflow Integration Test Suite")
    print("=" * 60)
    
    results = []
    
    # Run tests
    results.append(("MLflow Setup", test_mlflow_setup()))
    results.append(("MLflow Experiments", test_mlflow_experiments()))
    results.append(("Training Script", test_mlflow_training()))
    results.append(("Hyperparameter Tuning", test_hyperparameter_tuning()))
    results.append(("Data Availability", test_data_availability()))
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")
    
    print(f"\nTests passed: {passed}/{total}")
    
    if passed == total:
        print("\n✓ All tests passed! MLflow integration is ready.")
        print("\nNext steps:")
        print("  1. Start MLflow UI: mlflow ui --host 0.0.0.0 --port 5000")
        print("  2. Run training: python -m src.run_training_mlflow --epochs 3")
        print("  3. Run tuning: python -m src.hyperparameter_tuning --n_trials 5")
    else:
        print("\n⚠ Some tests failed. Please check the errors above.")
    
    return passed == total

if __name__ == '__main__':
    try:
        import pandas as pd
    except ImportError:
        print("⚠ pandas not installed, some checks may fail")
        pd = None
    
    success = main()
    sys.exit(0 if success else 1)

