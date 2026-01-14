# Stage 1A Specification: Data Assembly & Protein Feature Stubs

## Overview
This milestone creates the minimal inputs for Stage-1 modeling by establishing:
1. A canonical pair list of (ESR receptors × drug targets)
2. A SMILES table for 5 NSAIDs
3. A working protein feature encoder that outputs AAC and PseAAC stub features

## Key Outputs

### Data Files
- `data/raw/smiles_drugs.csv` - SMILES structures for 5 NSAIDs (ASPIRIN, CELECOXIB, DICLOFENAC, IBUPROFEN, NAPROXEN)
- `data/raw/drug_targets.fasta` - Protein sequences in Drug|Gene|UniProt format
- `data/interim/protein_features.parquet` - Encoded protein features (245 unique proteins)

### Features Generated
- **AAC (Amino Acid Composition)**: 20 features representing normalized amino acid frequencies
- **PseAAC stub**: 30 placeholder features (zeros) for future pseudo-amino acid composition
- **Metadata**: uniprot_id, gene, drug, sequence length

### Quality Control
- Validates sequences (min 50 residues, 20 standard amino acids only)
- Deduplicates by UniProt ID (keeps first occurrence)
- Generates QC report with statistics (AAC sum ≈1.0, length distribution)

## Usage
```bash
# Install dependencies
pip install -r requirements.txt

# (Optional) Validate input schemas
python -m src.io.schema_checks

# Generate protein features
python -m src.features.protein_features
```

## Next Steps
With protein features encoded, we can:
- Join receptor + target features for ESR pairs
- Add drug embeddings from SMILES
- Construct Stage-1 pairwise feature tables for training


