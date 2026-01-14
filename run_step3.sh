#!/bin/bash

# Stage 3: Dataset Assembly
# Merge protein + ligand + labels with scaffold splits

set -e  # Exit on any error

echo "=== Stage 3: Dataset Assembly ==="
echo "Starting at: $(date)"

# Check that previous stages completed
if [ ! -f "outputs/protein_step/protein_manifest.parquet" ]; then
    echo "Error: Stage 1 (protein) not completed. Run run_step1.sh first."
    exit 1
fi

if [ ! -f "outputs/ligand_step/ligand_manifest.parquet" ]; then
    echo "Error: Stage 2 (ligand) not completed. Run run_step2.sh first."
    exit 1
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate || source venv/Scripts/activate

# Install requirements
echo "Installing requirements..."
pip install -r requirements_step3.txt

# Create output directories
mkdir -p outputs/dataset_step

# Run Stage 3
echo "Running dataset assembly..."
python src/run_step3.py \
    --data-dir . \
    --protein-dir outputs/protein_step \
    --ligand-dir outputs/ligand_step \
    --output-dir outputs/dataset_step \
    --train-ratio 0.8 \
    --val-ratio 0.1 \
    --test-ratio 0.1

echo "=== Stage 3 Complete ==="
echo "Finished at: $(date)"

# Show results
echo ""
echo "Results:"
echo "- Samples: outputs/dataset_step/samples.parquet"
echo "- Split assignments: outputs/dataset_step/split_assignments.parquet"
echo "- Train indices: outputs/dataset_step/index_train.parquet"
echo "- Val indices: outputs/dataset_step/index_val.parquet"
echo "- Test indices: outputs/dataset_step/index_test.parquet"
echo "- QC report: outputs/dataset_step/qc_report.json"
echo "- Log file: outputs/dataset_step/run_log.txt"












