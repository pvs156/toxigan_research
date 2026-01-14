# Stage 1: Protein Feature Extraction

## Purpose
Extract amino acid sequence embeddings from BindingDB TSV files using the Facebook ESM-2 model.

## Inputs
- **TSV files**: BindingDB format files in the project root directory
- **Required column**: `BindingDB Target Chain  Sequence`

## Outputs
- `protein_manifest.parquet`: Metadata for unique protein sequences with embedding paths
- `pair_index.parquet`: Mapping from original TSV records to sequence hashes
- `cache/prot/*.npz`: Cached protein embeddings (320-D vectors)
- `qc_report.json`: Quality control statistics
- `run_log.txt`: Detailed execution log

## Key Features
- **Robust TSV parsing**: Handles multiple space separators and encoding issues
- **SHA-1 deduplication**: Eliminates duplicate sequences across files
- **Quality control**: Validates sequence length (30-4096 AA) and amino acid composition
- **Non-standard residue handling**: Masks invalid residues with 'X'
- **Deterministic caching**: Embeddings cached by sequence hash + model name
- **Mean-pooled embeddings**: 320-D vectors from ESM-2 model

## Expected Runtime
- **Small dataset** (< 100 sequences): 2-5 minutes
- **Medium dataset** (100-1000 sequences): 10-30 minutes  
- **Large dataset** (1000+ sequences): 1-3 hours

Runtime depends on:
- Number of unique sequences
- Sequence lengths
- GPU availability
- Cache hit rate

## Quality Control Flags
- `OK`: Valid sequence processed successfully
- `TOO_SHORT`: Sequence < 30 amino acids
- `TOO_LONG`: Sequence > 4096 amino acids
- `INVALID_CHARS`: Contains non-standard amino acids
- `MISSING_SEQUENCE`: Empty or missing sequence data

## Usage
```bash
bash run_step1.sh
```

Or directly:
```bash
python src/run_step1.py --data-dir . --output-dir outputs/protein_step
```

## Dependencies
See `requirements_step1.txt` for complete list. Key dependencies:
- PyTorch >= 2.0.0
- Transformers >= 4.21.0
- Pandas, NumPy, PyArrow












