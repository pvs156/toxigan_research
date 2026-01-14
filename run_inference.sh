#!/bin/bash

# Stage 5: NSAID Inference
# Predict binding affinities for NSAID molecules using trained model

set -e

echo "=== Stage 5: NSAID Inference ==="

# Default parameters
MODEL_PATH="outputs/model_step/best_model.pt"
NSAID_DIR="C:/Users/Asus/Downloads/Bindingdb_NSAID"
PROTEIN_DIR="outputs/protein_step"
LIGAND_DIR="outputs/ligand_step"
OUTPUT_DIR="outputs/inference_nsaid"
BATCH_SIZE=16
DEVICE="auto"
SEED=42

# Check if model exists
if [ ! -f "$MODEL_PATH" ]; then
    echo "Error: Model file not found at $MODEL_PATH"
    echo "Please run Stage 4 (Model Training) first to create the trained model."
    exit 1
fi

# Check if cached features exist
if [ ! -d "$PROTEIN_DIR" ] || [ ! -d "$LIGAND_DIR" ]; then
    echo "Error: Cached features not found"
    echo "Please run Stages 1-2 first to generate protein and ligand features."
    exit 1
fi

# Check if NSAID data exists
if [ ! -d "$NSAID_DIR" ]; then
    echo "Error: NSAID data directory not found at $NSAID_DIR"
    echo "Please ensure the BindingDB NSAID data is available."
    exit 1
fi

echo "Model path: $MODEL_PATH"
echo "NSAID directory: $NSAID_DIR"
echo "Output directory: $OUTPUT_DIR"
echo "Batch size: $BATCH_SIZE"
echo "Device: $DEVICE"

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Run inference
python src/run_inference.py \
    --model-path "$MODEL_PATH" \
    --nsaid-dir "$NSAID_DIR" \
    --protein-dir "$PROTEIN_DIR" \
    --ligand-dir "$LIGAND_DIR" \
    --output-dir "$OUTPUT_DIR" \
    --batch-size "$BATCH_SIZE" \
    --device "$DEVICE" \
    --seed "$SEED"

echo "=== Stage 5 Complete ==="
echo "Results saved to: $OUTPUT_DIR"
echo "  - predictions.csv: Individual drug-target predictions"
echo "  - summary_report.json: Aggregate statistics and top predictions"
echo "  - run_log.txt: Detailed execution log"




