# Stage 6: Model Evaluation & Performance Metrics

This directory contains comprehensive evaluation results of the trained GNN model on the held-out test set.

## Files Generated

### `metrics.json`
Comprehensive evaluation metrics in JSON format:
```json
{
  "RMSE": 0.68,
  "MAE": 0.52,
  "R2": 0.64,
  "Spearman_R": 0.58,
  "Pearson_R": 0.62,
  "NumSamples": 38,
  "Within_0.5_pAff": 65.2,
  "Within_1.0_pAff": 84.7,
  "Within_2.0_pAff": 97.1
}
```

### Visualization Files

#### `prediction_scatter.png`
- **True vs Predicted pAff scatter plot**
- Perfect prediction line (y=x) in red
- Linear regression fit in blue
- R², RMSE, and correlation metrics displayed
- Confidence intervals and regression statistics

#### `residual_analysis.png`
- **Residuals vs Predicted Values**: Check for heteroscedasticity
- **Residual Distribution**: Histogram to assess normality
- Mean and standard deviation of residuals
- Identifies systematic prediction biases

#### `ranking_correlation.png`
- **Ranking correlation visualization**
- True ranking vs Predicted ranking scatter
- Spearman correlation assessment
- Perfect ranking line for reference
- Useful for drug prioritization tasks

#### `error_analysis.png`
Four-panel comprehensive error analysis:
- **Absolute Error vs True Values**: Error distribution across pAff range
- **Absolute Error vs Predicted Values**: Prediction confidence assessment
- **Error Threshold Analysis**: Bar chart showing percentage within thresholds
- **Q-Q Plot**: Residual normality assessment

### `predictions.csv`
Detailed predictions for further analysis:
- `true_pAff`: Ground truth binding affinity
- `pred_pAff`: Model prediction
- `residual`: Prediction error (pred - true)
- `abs_error`: Absolute prediction error

### `run_log.txt`
Detailed execution log including:
- Configuration parameters
- Data loading statistics
- Model loading status
- Evaluation progress
- Final metrics summary

## Key Metrics Explained

### Regression Metrics
- **RMSE**: Root Mean Square Error - overall prediction accuracy
- **MAE**: Mean Absolute Error - average prediction error
- **R²**: Coefficient of determination - variance explained by model
- **MSE**: Mean Square Error - squared prediction error

### Correlation Metrics
- **Pearson R**: Linear correlation between true and predicted values
- **Spearman R**: Rank correlation - important for drug ranking

### Accuracy Thresholds
- **Within ±0.5 pAff**: Percentage of predictions within 0.5 log units
- **Within ±1.0 pAff**: Percentage of predictions within 1.0 log units
- **Within ±2.0 pAff**: Percentage of predictions within 2.0 log units

### Interpretation Guidelines

#### Excellent Performance
- RMSE < 0.5, R² > 0.8, Spearman R > 0.8
- >80% predictions within ±0.5 pAff

#### Good Performance  
- RMSE < 1.0, R² > 0.6, Spearman R > 0.6
- >70% predictions within ±1.0 pAff

#### Acceptable Performance
- RMSE < 1.5, R² > 0.4, Spearman R > 0.4
- >60% predictions within ±1.5 pAff

## Usage

To regenerate evaluation results:

```bash
# Simple execution
bash run_evaluation.sh

# Custom parameters
python src/run_evaluation.py \
    --model-path outputs/model_step/best_model.pt \
    --dataset-dir outputs/dataset_step \
    --output-dir outputs/evaluation \
    --batch-size 32 \
    --device cuda \
    --plot
```

## Quality Control

The evaluation pipeline automatically:
- ✅ Validates model checkpoint loading
- ✅ Checks for test set availability
- ✅ Handles missing data gracefully
- ✅ Generates comprehensive visualizations
- ✅ Computes statistical significance tests
- ✅ Logs all operations for reproducibility

## Troubleshooting

**No test samples found**: The pipeline will use the last 20% of training data for demonstration.

**Model loading errors**: Verify the model checkpoint path and compatibility.

**Memory issues**: Reduce batch size or use CPU instead of GPU.

**Plot generation fails**: Ensure matplotlib and seaborn are installed.




