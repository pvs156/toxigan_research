# Stage 5: Evaluation & Inference

## Purpose
Evaluate the trained model on held-out scaffolds and generate predictions for new NSAID drugs against target receptors.

## Inputs
- **Trained model**: `outputs/model_step/best_model.pt`
- **Dataset splits**: Train/val/test indices from Stage 3
- **Protein/ligand features**: From Stages 1 and 2

## Outputs
- `evaluation_results.json`: Comprehensive evaluation metrics and results
- `{train/val/test}_predictions.csv`: Detailed predictions for each split
- `{train/val/test}_predictions_vs_actual.png`: Scatter plots of predictions vs actual
- `{train/val/test}_residuals.png`: Residual analysis plots
- `nsaid_predictions.csv`: NSAID drug-receptor binding predictions
- `nsaid_heatmap.png`: Heatmap visualization of NSAID predictions
- `run_log.txt`: Detailed execution log

## Evaluation Metrics

### Regression Metrics
- **RMSE**: Root Mean Squared Error (lower is better)
- **MAE**: Mean Absolute Error (lower is better)
- **Pearson R**: Linear correlation coefficient (higher is better)
- **Spearman R**: Rank correlation coefficient (higher is better)

### Performance Benchmarks
- **Good model**: RMSE < 1.5, Pearson R > 0.6
- **Excellent model**: RMSE < 1.0, Pearson R > 0.8
- **State-of-art**: RMSE < 0.8, Pearson R > 0.9

## NSAID Drug Predictions

### Included Drugs
- **Ibuprofen**: Non-selective COX inhibitor
- **Naproxen**: Non-selective COX inhibitor
- **Aspirin**: Irreversible COX inhibitor
- **Celecoxib**: Selective COX-2 inhibitor
- **Diclofenac**: Non-selective COX inhibitor
- **Indomethacin**: Non-selective COX inhibitor
- **Meloxicam**: Preferential COX-2 inhibitor
- **Piroxicam**: Non-selective COX inhibitor

### Target Receptors
- **ESR1**: Estrogen Receptor Alpha
- **ESR2**: Estrogen Receptor Beta

### Prediction Output
For each drug-receptor pair:
- **Predicted pAff**: Binding affinity as -log10(M)
- **Predicted affinity (nM)**: Converted to nanomolar units
- **Binding strength**: Categorical assessment (Strong/Moderate/Weak)

### Interpretation
- **pAff > 7**: Strong binding (< 100 nM)
- **pAff 5-7**: Moderate binding (100 nM - 10 μM)  
- **pAff < 5**: Weak binding (> 10 μM)

## Visualization Features

### Prediction Plots
- **Scatter plots**: Predicted vs actual pAff values
- **Perfect prediction line**: Diagonal reference line
- **Metrics overlay**: RMSE, MAE, correlation coefficients

### Residual Analysis
- **Residuals vs predicted**: Check for systematic bias
- **Residual histogram**: Assess error distribution normality

### NSAID Heatmap
- **Drug-receptor matrix**: Visual comparison of binding predictions
- **Color coding**: Darker colors indicate stronger predicted binding

## Expected Runtime
- **Small dataset** (< 1000 samples): 2-5 minutes
- **Medium dataset** (1000-10000 samples): 5-15 minutes
- **Large dataset** (10000+ samples): 15-45 minutes

Runtime includes:
- Model evaluation on all splits
- Prediction visualization generation
- NSAID drug processing and prediction

## Usage
```bash
bash run_step5.sh
```

Or directly:
```bash
python src/run_step5.py \
    --model-dir outputs/model_step \
    --dataset-dir outputs/dataset_step \
    --output-dir outputs/eval_step \
    --generate-nsaid
```

## Command Line Options
- `--model-file`: Model checkpoint to load (default: "best_model.pt")
- `--device`: Computation device ("cpu", "cuda", or "auto")
- `--generate-nsaid`: Enable NSAID prediction generation

## Dependencies
See `requirements_step5.txt` for complete list. Key dependencies:
- PyTorch >= 2.0.0
- PyTorch Geometric >= 2.3.0
- RDKit >= 2022.9.1 (for NSAID processing)
- Transformers >= 4.21.0 (for new protein sequences)
- Matplotlib, Seaborn for visualization
- Scipy for statistics

## Output Interpretation

### Model Performance
- Compare metrics across train/val/test splits
- Look for overfitting (large train-test gap)
- Check correlation coefficients for predictive power

### NSAID Predictions
- Higher pAff values indicate stronger predicted binding
- Consider known pharmacology for validation
- Use predictions to prioritize experimental testing

## Troubleshooting
- **Model loading errors**: Ensure Stage 4 completed successfully
- **Memory issues**: Reduce batch size in evaluation
- **NSAID processing failures**: Check RDKit installation
- **Visualization errors**: Ensure matplotlib backend is properly configured












