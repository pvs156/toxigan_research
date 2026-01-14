# Stage 3: Dataset Assembly

## Purpose
Merge protein embeddings and ligand graphs with affinity labels to build a train-ready dataset with scaffold-based splits.

## Inputs
- **Protein features**: `outputs/protein_step/protein_manifest.parquet` and `pair_index.parquet`
- **Ligand features**: `outputs/ligand_step/ligand_manifest.parquet` and `pair_index_lig.parquet`
- **TSV files**: BindingDB format files with affinity data

## Outputs
- `samples.parquet`: Merged dataset with protein-ligand pairs and pAff labels
- `split_assignments.parquet`: Scaffold-based train/val/test assignments
- `index_train.parquet`, `index_val.parquet`, `index_test.parquet`: Split indices
- `qc_report.json`: Dataset statistics and quality metrics
- `run_log.txt`: Detailed execution log

## Key Features
- **Affinity extraction**: Converts Ki/Kd/IC50/EC50 values to pAff = -log10(M)
- **Data merging**: Links protein embeddings and ligand graphs by hash keys
- **Deduplication**: Averages multiple measurements for same protein-ligand pairs
- **Scaffold splitting**: Uses Bemis-Murcko scaffolds for train/val/test splits (80/10/10)
- **Leakage validation**: Ensures no scaffold overlap between splits
- **PyTorch dataset**: Creates ready-to-use dataset class for training

## Expected Runtime
- **Small dataset** (< 1000 samples): 1-5 minutes
- **Medium dataset** (1000-10000 samples): 5-15 minutes
- **Large dataset** (10000+ samples): 15-60 minutes

Runtime depends on:
- Number of samples
- Scaffold complexity
- Deduplication requirements

## Dataset Structure
Each sample contains:
- **seq_hash**: Protein sequence identifier
- **smiles_hash**: Ligand SMILES identifier  
- **canonical_smiles**: Standardized SMILES string
- **pAff**: Binding affinity as -log10(M)
- **has_ki/kd/ic50/ec50**: Boolean flags for available affinity types
- **source_file**: Original TSV file name

## PyTorch Dataset
The `BindingAffinityDataset` class returns:
- **ligand_graph**: PyTorch Geometric Data object
- **protein_vector**: 320-D ESM-2 embedding tensor
- **pAff**: Binding affinity target tensor
- **assay_flags**: Dictionary of available affinity measurements

## Scaffold Splitting
- **Purpose**: Prevents data leakage by ensuring chemically similar molecules don't appear in multiple splits
- **Method**: Bemis-Murcko scaffold computation with deterministic assignment
- **Validation**: Automatic check for scaffold overlap between splits
- **Balance**: Largest scaffolds assigned first for more balanced splits

## Quality Control
- **Missing data**: Filters out samples without valid protein/ligand features
- **Affinity validation**: Requires at least one valid Ki/Kd/IC50/EC50 measurement
- **Hash validation**: Ensures protein and ligand hashes exist in manifests
- **Split integrity**: Validates no scaffold leakage between train/val/test

## Usage
```bash
bash run_step3.sh
```

Or directly:
```bash
python src/run_step3.py \
    --protein-dir outputs/protein_step \
    --ligand-dir outputs/ligand_step \
    --output-dir outputs/dataset_step
```

## Dependencies
See `requirements_step3.txt` for complete list. Key dependencies:
- PyTorch >= 2.0.0
- RDKit >= 2022.9.1 (for scaffold computation)
- Pandas, NumPy, Scikit-learn
- PyArrow for parquet files

## Troubleshooting
- **Missing manifests**: Ensure Stages 1 and 2 completed successfully
- **No valid samples**: Check TSV files have required affinity columns
- **Scaffold errors**: Some molecules may not have computable scaffolds (handled gracefully)












