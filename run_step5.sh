#!/bin/bash

# Stage 5: Evaluation & Inference
# Evaluate model and generate NSAID predictions

set -e  # Exit on any error

echo "=== Stage 5: Evaluation & Inference ==="
echo "Starting at: $(date)"

# Check that previous stages completed
if [ ! -f "outputs/model_step/best_model.pt" ]; then
    echo "Error: Stage 4 (training) not completed. Run run_step4.sh first."
    exit 1
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate || source venv/Scripts/activate

# Install requirements
echo "Installing requirements..."
pip install -r requirements_step5.txt

# Create output directories
mkdir -p outputs/eval_step

# Run Stage 5
echo "Running model evaluation and inference..."
python src/run_step5.py \
    --model-dir outputs/model_step \
    --dataset-dir outputs/dataset_step \
    --protein-dir outputs/protein_step \
    --ligand-dir outputs/ligand_step \
    --output-dir outputs/eval_step \
    --model-file best_model.pt \
    --device auto \
    --generate-nsaid

echo "=== Stage 5 Complete ==="
echo "Finished at: $(date)"

# Show results
echo ""
echo "Results:"
echo "- Evaluation results: outputs/eval_step/evaluation_results.json"
echo "- Test predictions: outputs/eval_step/test_predictions.csv"
echo "- Prediction plots: outputs/eval_step/*_predictions_vs_actual.png"
echo "- Residual plots: outputs/eval_step/*_residuals.png"
echo "- NSAID predictions: outputs/eval_step/nsaid_predictions.csv"
echo "- NSAID heatmap: outputs/eval_step/nsaid_heatmap.png"
echo "- Log file: outputs/eval_step/run_log.txt"












