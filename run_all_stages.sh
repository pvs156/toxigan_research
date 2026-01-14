#!/bin/bash

# Master script to run all 5 stages of the drug-receptor binding prediction pipeline

set -e  # Exit on any error

echo "========================================"
echo "Drug-Receptor Binding Prediction Pipeline"
echo "========================================"
echo "Starting full pipeline at: $(date)"
echo ""

# Check for TSV files
if [ ! -f "*.tsv" ]; then
    echo "Warning: No TSV files found in current directory."
    echo "Please ensure BindingDB TSV files are present before running."
fi

# Stage 1: Protein Feature Extraction
echo "Running Stage 1: Protein Feature Extraction..."
bash run_step1.sh
echo "✓ Stage 1 completed successfully"
echo ""

# Stage 2: Ligand Feature Extraction  
echo "Running Stage 2: Ligand Feature Extraction..."
bash run_step2.sh
echo "✓ Stage 2 completed successfully"
echo ""

# Stage 3: Dataset Assembly
echo "Running Stage 3: Dataset Assembly..."
bash run_step3.sh
echo "✓ Stage 3 completed successfully"
echo ""

# Stage 4: Model Training
echo "Running Stage 4: Model Training..."
bash run_step4.sh
echo "✓ Stage 4 completed successfully"
echo ""

# Stage 5: Evaluation & Inference
echo "Running Stage 5: Evaluation & Inference..."
bash run_step5.sh
echo "✓ Stage 5 completed successfully"
echo ""

echo "========================================"
echo "Pipeline completed successfully!"
echo "Finished at: $(date)"
echo ""
echo "Results Summary:"
echo "- Protein features: outputs/protein_step/"
echo "- Ligand features: outputs/ligand_step/"
echo "- Dataset: outputs/dataset_step/"
echo "- Trained model: outputs/model_step/"
echo "- Evaluation: outputs/eval_step/"
echo ""
echo "Key outputs:"
echo "- Best model: outputs/model_step/best_model.pt"
echo "- Training curves: outputs/model_step/training_curves.png"
echo "- Test predictions: outputs/eval_step/test_predictions.csv"
echo "- NSAID predictions: outputs/eval_step/nsaid_predictions.csv"
echo "========================================"












