#!/bin/bash

# Stage 4: Full Model Training and Optimization
# Comprehensive training with proper hyperparameters and monitoring

set -e

echo "=== Stage 4: Full Model Training ==="

# Default parameters
DATASET_DIR="outputs/dataset_step"
PROTEIN_DIR="outputs/protein_step"
LIGAND_DIR="outputs/ligand_step"
SAVE_DIR="outputs/models"
LOG_DIR="outputs/training_logs"
EPOCHS=80
BATCH_SIZE=32
LEARNING_RATE=1e-3
OPTIMIZER="adamw"
WEIGHT_DECAY=1e-5
SCHEDULER="plateau"
EARLY_STOPPING=10
DEVICE="auto"
SEED=42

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

echo "Configuration:"
echo "  Dataset directory: $DATASET_DIR"
echo "  Save directory: $SAVE_DIR"
echo "  Log directory: $LOG_DIR"
echo "  Epochs: $EPOCHS"
echo "  Batch size: $BATCH_SIZE"
echo "  Learning rate: $LEARNING_RATE"
echo "  Optimizer: $OPTIMIZER"
echo "  Weight decay: $WEIGHT_DECAY"
echo "  Scheduler: $SCHEDULER"
echo "  Early stopping patience: $EARLY_STOPPING"
echo "  Device: $DEVICE"

# Create output directories
mkdir -p "$SAVE_DIR"
mkdir -p "$LOG_DIR"

# Run training
python src/run_training.py \
    --dataset-dir "$DATASET_DIR" \
    --protein-dir "$PROTEIN_DIR" \
    --ligand-dir "$LIGAND_DIR" \
    --save-dir "$SAVE_DIR" \
    --log-dir "$LOG_DIR" \
    --epochs "$EPOCHS" \
    --batch-size "$BATCH_SIZE" \
    --learning-rate "$LEARNING_RATE" \
    --optimizer "$OPTIMIZER" \
    --weight-decay "$WEIGHT_DECAY" \
    --scheduler "$SCHEDULER" \
    --early-stopping "$EARLY_STOPPING" \
    --device "$DEVICE" \
    --seed "$SEED"

echo "=== Training Complete ==="
echo "Results saved to:"
echo "  Models: $SAVE_DIR"
echo "    - best_model.pt: Best validation loss checkpoint"
echo "    - last_model.pt: Final epoch model"
echo "  Logs: $LOG_DIR"
echo "    - training_curves.png: Loss and metric curves"
echo "    - lr_schedule.png: Learning rate schedule"
echo "    - training_log.json: Complete training history"
echo "    - training_log.txt: Detailed execution log"

# Check if best model was created
if [ -f "$SAVE_DIR/best_model.pt" ]; then
    echo ""
    echo "✅ Training successful! Best model checkpoint created."
    echo "You can now run Stage 6 evaluation with the trained model."
else
    echo ""
    echo "❌ Training may have failed - no best model checkpoint found."
    exit 1
fi




