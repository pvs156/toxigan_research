#!/bin/bash

# Stage 2: Ligand Feature Extraction
# Extract 3D molecular graphs from SMILES strings

set -e  # Exit on any error

echo "=== Stage 2: Ligand Feature Extraction ==="
echo "Starting at: $(date)"

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate || source venv/Scripts/activate

# Install requirements
echo "Installing requirements..."
pip install -r requirements_step2.txt

# Create output directories
mkdir -p outputs/ligand_step/cache/lig

# Run Stage 2
echo "Running ligand feature extraction..."
python src/run_step2.py \
    --data-dir . \
    --output-dir outputs/ligand_step \
    --max-atoms 100 \
    --timeout 30 \
    --n-workers 4

echo "=== Stage 2 Complete ==="
echo "Finished at: $(date)"

# Show results
echo ""
echo "Results:"
echo "- Ligand manifest: outputs/ligand_step/ligand_manifest.parquet"
echo "- Pair index: outputs/ligand_step/pair_index_lig.parquet"
echo "- 3D graphs cache: outputs/ligand_step/cache/lig/"
echo "- QC report: outputs/ligand_step/qc_report.json"
echo "- Log file: outputs/ligand_step/run_log.txt"












