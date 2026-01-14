#!/bin/bash

# Stage 4: Model Training
# Train hybrid GNN model for binding prediction

set -e  # Exit on any error

echo "=== Stage 4: Model Training ==="
echo "Starting at: $(date)"

# Check that previous stages completed
if [ ! -f "outputs/dataset_step/samples.parquet" ]; then
    echo "Error: Stage 3 (dataset) not completed. Run run_step3.sh first."
    exit 1
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate || source venv/Scripts/activate

# Install requirements
echo "Installing requirements..."
pip install -r requirements_step4.txt

# Create output directories
mkdir -p outputs/model_step

# Run Stage 4
echo "Running model training..."
python src/run_step4.py \
    --dataset-dir outputs/dataset_step \
    --protein-dir outputs/protein_step \
    --ligand-dir outputs/ligand_step \
    --output-dir outputs/model_step \
    --gnn-type schnet \
    --batch-size 32 \
    --learning-rate 1e-4 \
    --max-epochs 100 \
    --patience 10 \
    --device auto

echo "=== Stage 4 Complete ==="
echo "Finished at: $(date)"

# Show results
echo ""
echo "Results:"
echo "- Best model: outputs/model_step/best_model.pt"
echo "- Final model: outputs/model_step/final_model.pt"
echo "- Training curves: outputs/model_step/training_curves.png"
echo "- Training history: outputs/model_step/training_history.json"
echo "- Log file: outputs/model_step/run_log.txt"












