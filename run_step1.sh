#!/bin/bash

# Stage 1: Protein Feature Extraction
# Extract ESM-2 embeddings from BindingDB TSV files

set -e  # Exit on any error

echo "=== Stage 1: Protein Feature Extraction ==="
echo "Starting at: $(date)"

# Check if virtual environment exists, create if not
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate || source venv/Scripts/activate

# Install requirements
echo "Installing requirements..."
pip install -r requirements_step1.txt

# Create output directories
mkdir -p outputs/protein_step/cache/prot

# Run Stage 1
echo "Running protein feature extraction..."
python src/run_step1.py \
    --data-dir . \
    --output-dir outputs/protein_step \
    --model-name facebook/esm2_t6_8M_UR50D \
    --device auto

echo "=== Stage 1 Complete ==="
echo "Finished at: $(date)"

# Show results
echo ""
echo "Results:"
echo "- Protein manifest: outputs/protein_step/protein_manifest.parquet"
echo "- Pair index: outputs/protein_step/pair_index.parquet" 
echo "- Embeddings cache: outputs/protein_step/cache/prot/"
echo "- QC report: outputs/protein_step/qc_report.json"
echo "- Log file: outputs/protein_step/run_log.txt"












