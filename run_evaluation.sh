#!/bin/bash

# Stage 6: Model Evaluation & Performance Metrics
# Evaluate trained model on held-out test set

set -e

echo "=== Stage 6: Model Evaluation ==="

# Default parameters
MODEL_PATH="outputs/model_step/best_model.pt"
DATASET_DIR="outputs/dataset_step"
PROTEIN_DIR="outputs/protein_step"
LIGAND_DIR="outputs/ligand_step"
OUTPUT_DIR="outputs/evaluation"
BATCH_SIZE=16
DEVICE="auto"
SEED=42

# Check if model exists
if [ ! -f "$MODEL_PATH" ]; then
    echo "Error: Model file not found at $MODEL_PATH"
    echo "Please run Stage 4 (Model Training) first to create the trained model."
    exit 1
fi

# Check if dataset exists
if [ ! -d "$DATASET_DIR" ]; then
    echo "Error: Dataset directory not found at $DATASET_DIR"
    echo "Please run Stage 3 (Dataset Assembly) first."
    exit 1
fi

# Check if cached features exist
if [ ! -d "$PROTEIN_DIR" ] || [ ! -d "$LIGAND_DIR" ]; then
    echo "Error: Cached features not found"
    echo "Please run Stages 1-2 first to generate protein and ligand features."
    exit 1
fi

echo "Model path: $MODEL_PATH"
echo "Dataset directory: $DATASET_DIR"
echo "Output directory: $OUTPUT_DIR"
echo "Batch size: $BATCH_SIZE"
echo "Device: $DEVICE"

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Run evaluation
python src/run_evaluation.py \
    --model-path "$MODEL_PATH" \
    --dataset-dir "$DATASET_DIR" \
    --protein-dir "$PROTEIN_DIR" \
    --ligand-dir "$LIGAND_DIR" \
    --output-dir "$OUTPUT_DIR" \
    --batch-size "$BATCH_SIZE" \
    --device "$DEVICE" \
    --plot \
    --seed "$SEED"

echo "=== Stage 6 Complete ==="
echo "Results saved to: $OUTPUT_DIR"
echo "Files generated:"
echo "  - metrics.json: Comprehensive evaluation metrics"
echo "  - prediction_scatter.png: True vs predicted scatter plot"
echo "  - residual_analysis.png: Residual analysis plots"
echo "  - ranking_correlation.png: Spearman correlation visualization"
echo "  - error_analysis.png: Error distribution analysis"
echo "  - predictions.csv: Detailed predictions for further analysis"
echo "  - run_log.txt: Execution log"




