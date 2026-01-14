# Stage 2: Ligand Feature Extraction

## Purpose
Extract 3D molecular graphs from SMILES strings using RDKit and PyTorch Geometric.

## Inputs
- **TSV files**: BindingDB format files in the project root directory
- **Required column**: `Ligand SMILES`

## Outputs
- `ligand_manifest.parquet`: Metadata for unique molecules with graph paths
- `pair_index_lig.parquet`: Mapping from original TSV records to SMILES hashes
- `cache/lig/*.pt`: Cached 3D molecular graphs (PyTorch Geometric format)
- `qc_report.json`: Quality control statistics
- `run_log.txt`: Detailed execution log

## Key Features
- **SMILES canonicalization**: Standardizes molecular representations
- **3D conformer generation**: ETKDGv3 → MMFF94 → UFF fallback optimization
- **Molecular sanitization**: Removes salts and neutralizes charges
- **Graph conversion**: Creates PyTorch Geometric Data objects with:
  - `z`: Atomic numbers (node features)
  - `pos`: 3D coordinates
  - `edge_index`: Bond connectivity
  - `edge_attr`: Bond types and aromaticity
- **Parallel processing**: Multiprocessing for faster conformer generation
- **Deterministic caching**: Graphs cached by SMILES hash

## Expected Runtime
- **Small dataset** (< 100 molecules): 5-15 minutes
- **Medium dataset** (100-1000 molecules): 30 minutes - 2 hours
- **Large dataset** (1000+ molecules): 2-8 hours

Runtime depends on:
- Number of unique SMILES
- Molecular complexity
- Number of CPU cores
- Cache hit rate

## Quality Control Flags
- `OK`: Valid 3D graph generated successfully
- `INVALID_SMILES`: Cannot parse SMILES string
- `TOO_LARGE`: Molecule exceeds maximum atom limit (default: 100)
- `FAILED_3D`: Cannot generate 3D conformer
- `FAILED_MMFF`: Force field optimization failed
- `UFF_OPTIMIZED`: MMFF failed, used UFF instead
- `GRAPH_CONVERSION_FAILED`: Error converting to graph format

## Graph Structure
Each molecule is converted to a `torch_geometric.data.Data` object:
- **Nodes**: Atoms with atomic numbers as features
- **Edges**: Chemical bonds with type and aromaticity
- **Positions**: 3D coordinates from optimized conformer

## Usage
```bash
bash run_step2.sh
```

Or directly:
```bash
python src/run_step2.py --data-dir . --output-dir outputs/ligand_step --n-workers 4
```

## Dependencies
See `requirements_step2.txt` for complete list. Key dependencies:
- PyTorch >= 2.0.0
- PyTorch Geometric >= 2.3.0
- RDKit >= 2022.9.1
- Pandas, NumPy, PyArrow

## Troubleshooting
- **RDKit installation**: Use conda for easier RDKit installation
- **Memory issues**: Reduce `--n-workers` or `--max-atoms`
- **Timeout errors**: Increase `--timeout` for complex molecules












