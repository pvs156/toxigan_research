# Testing MLflow Integration for ToxiGAN

## Quick Test Guide

### 1. Start MLflow UI (View Existing Results)

```bash
# Start MLflow tracking server
mlflow ui --host 0.0.0.0 --port 5000
```

Then open in browser: **http://localhost:5000**

You should see:
- Experiment: `ToxiGAN_Training`
- Multiple runs with tracked metrics
- Plots and artifacts

### 2. Run a Quick Training Test (2-3 epochs)

```bash
python -m src.run_training_mlflow \
    --prot_dir outputs/protein_step \
    --lig_dir outputs/ligand_step \
    --dataset_dir outputs/dataset_step \
    --epochs 3 \
    --batch_size 16 \
    --learning_rate 1e-3 \
    --optimizer adamw \
    --scheduler plateau \
    --early_stopping 10 \
    --device auto \
    --save_dir outputs/models_mlflow \
    --log_dir outputs/training_logs_mlflow \
    --seed 42 \
    --experiment_name "ToxiGAN_Training" \
    --run_name "test_run_$(date +%Y%m%d_%H%M%S)"
```

**What to check:**
- ✓ Training completes without errors
- ✓ Metrics logged in MLflow (check UI)
- ✓ Model checkpoint saved
- ✓ Training plots generated

### 3. Test Hyperparameter Tuning (Small Test - 5 trials)

```bash
python -m src.hyperparameter_tuning \
    --prot_dir outputs/protein_step \
    --lig_dir outputs/ligand_step \
    --dataset_dir outputs/dataset_step \
    --n_trials 5 \
    --device auto \
    --seed 42 \
    --experiment_name "ToxiGAN_Tuning_Test"
```

**What to check:**
- ✓ Multiple trials run successfully
- ✓ Best parameters logged
- ✓ Trial metrics visible in MLflow UI

### 4. Test Model Evaluation with MLflow

```bash
python -m src.mlflow_evaluation \
    --model_path outputs/models_mlflow/last_model.pt \
    --test_index outputs/dataset_step/index_test.parquet \
    --prot_manifest outputs/protein_step/protein_manifest.parquet \
    --lig_manifest outputs/ligand_step/ligand_manifest.parquet \
    --output_dir outputs/evaluation_mlflow_test \
    --experiment_name "ToxiGAN_Evaluation_Test"
```

**What to check:**
- ✓ Evaluation metrics logged
- ✓ Prediction plots generated
- ✓ Results saved to artifacts

### 5. Verify MLflow Tracking

```python
# Quick Python check
import mlflow

mlflow.set_tracking_uri('file:./mlruns')
exp = mlflow.get_experiment_by_name('ToxiGAN_Training')
if exp:
    runs = mlflow.search_runs(experiment_ids=[exp.experiment_id])
    print(f"✓ Found {len(runs)} runs")
    if len(runs) > 0:
        latest = runs.iloc[0]
        print(f"✓ Latest run: {latest['tags.mlflow.runName']}")
        print(f"✓ Metrics: {list([k for k in latest.keys() if k.startswith('metrics.')])}")
```

## Complete Test Scenarios

### Scenario 1: Full Training Pipeline Test
```bash
# Run full training (80 epochs)
python -m src.run_training_mlflow \
    --epochs 80 \
    --batch_size 32 \
    --learning_rate 1e-3 \
    --experiment_name "ToxiGAN_Full_Training" \
    --run_name "full_training_test"
```

### Scenario 2: Hyperparameter Optimization Test
```bash
# Run 20 trials
python -m src.hyperparameter_tuning \
    --n_trials 20 \
    --experiment_name "ToxiGAN_Tuning_20_Trials"
```

### Scenario 3: Compare Multiple Experiments
```bash
# Run 3 different experiments with different learning rates
for lr in 1e-4 1e-3 1e-2; do
    python -m src.run_training_mlflow \
        --epochs 5 \
        --learning_rate $lr \
        --experiment_name "ToxiGAN_LR_Comparison" \
        --run_name "lr_${lr}"
done
```

## Verification Checklist

### ✓ MLflow Setup
- [ ] MLflow installed (`pip install mlflow`)
- [ ] Optuna installed (`pip install optuna`)
- [ ] Directories created (`mlruns/`, `mlflow_artifacts/`)

### ✓ Training Integration
- [ ] Training runs complete successfully
- [ ] Metrics logged to MLflow
- [ ] Model checkpoints saved
- [ ] Training plots generated

### ✓ Hyperparameter Tuning
- [ ] Optuna trials run successfully
- [ ] Best parameters logged
- [ ] Trial metrics visible in MLflow

### ✓ Evaluation Integration
- [ ] Evaluation metrics logged
- [ ] Prediction plots generated
- [ ] Results saved as artifacts

### ✓ MLflow UI
- [ ] UI accessible at http://localhost:5000
- [ ] Experiments visible
- [ ] Runs comparable
- [ ] Artifacts downloadable

## Troubleshooting

### Issue: MLflow UI not accessible
**Solution:** Check if port 5000 is available
```bash
# Windows
netstat -ano | findstr :5000

# Try different port
mlflow ui --port 5001
```

### Issue: No runs visible
**Solution:** Check tracking URI
```bash
# Verify tracking URI
python -c "import mlflow; mlflow.set_tracking_uri('file:./mlruns'); print(mlflow.get_tracking_uri())"
```

### Issue: Training fails
**Solution:** Check logs and dependencies
```bash
# Check training logs
cat outputs/training_logs_mlflow/training_log.txt

# Verify dependencies
pip install -r requirements_mlflow.txt
```

## Expected Results

After running tests, you should see:

1. **MLflow UI:**
   - Multiple experiments listed
   - Runs with tracked metrics
   - Hyperparameters logged
   - Plots and artifacts available

2. **File Structure:**
   ```
   mlruns/
   ├── 885378018185269727/  # Experiment ID
   │   └── [run_id]/
   │       ├── metrics/
   │       ├── params/
   │       └── artifacts/
   
   outputs/
   ├── models_mlflow/
   │   ├── best_model.pt
   │   └── last_model.pt
   └── training_logs_mlflow/
       ├── training_curves.png
       ├── lr_schedule.png
       └── training_log.json
   ```

3. **Metrics Tracked:**
   - Training loss (per epoch)
   - Validation loss (per epoch)
   - RMSE, MAE, R²
   - Spearman/Pearson correlations
   - Learning rate schedule


