#!/bin/bash
# Option 1 Pipeline: Extract training data from validation files and create test dataset

echo "=================================================================================="
echo "OPTION 1 PIPELINE: Extract Training Data + Create Test Dataset"
echo "=================================================================================="

# Step 1: Extract training data from validation files
echo ""
echo "Step 1: Extracting training data from validation files..."
echo "----------------------------------------------------------------------"
python src/prepare_validation_training_data.py \
    --data_dir data/data_set_3 \
    --output_dir outputs/validation_training \
    --protein_dir outputs/protein_step \
    --ligand_dir outputs/ligand_step

if [ $? -ne 0 ]; then
    echo "ERROR: Failed to extract training data"
    exit 1
fi

# Step 2: Create test dataset (9 drugs × 6 receptors)
echo ""
echo "Step 2: Creating test dataset (9 drugs × 6 receptors)..."
echo "----------------------------------------------------------------------"
python src/create_test_dataset_9drugs_6receptors.py \
    --output_dir outputs/test_dataset_9drugs_6receptors \
    --protein_dir outputs/protein_step \
    --ligand_dir outputs/ligand_step

if [ $? -ne 0 ]; then
    echo "ERROR: Failed to create test dataset"
    exit 1
fi

echo ""
echo "=================================================================================="
echo "PIPELINE COMPLETE!"
echo "=================================================================================="
echo ""
echo "Outputs:"
echo "  1. Training data: outputs/validation_training/"
echo "  2. Test dataset: outputs/test_dataset_9drugs_6receptors/"
echo ""
echo "Next steps:"
echo "  1. Combine training data with existing dataset"
echo "  2. Train model with augmented data"
echo "  3. Make predictions on test dataset"
echo ""








