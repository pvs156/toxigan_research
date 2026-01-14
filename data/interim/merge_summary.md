# Drug-Protein Feature Merge Summary

## Input Data

- Pairwise protein features: (1516, 107)
- Drug embeddings: (5, 129)

## Merged Dataset

- Total rows: 1516
- Total columns: 235
- Missing values: 0

## Feature Composition

- Metadata: 5 columns
  - Receptor_Gene, Receptor_UniProt, Drug, Target_Gene, Target_UniProt

- Receptor features: 51 columns
  - AAC: 50
  - PseAAC: 30
  - Length: 1

- Target features: 51 columns
  - AAC: 50
  - PseAAC: 30
  - Length: 1

- Drug features: 128 columns
  - GNN embeddings from molecular graphs

## Total Feature Dimensions

**230 dimensions** (51 receptor + 51 target + 128 drug)

## Sample Statistics

- Unique receptors: 2
- Unique targets: 243
- Unique drugs: 5

## Pairs by Drug

- ASPIRIN: 330 pairs
- CELECOXIB: 274 pairs
- DICLOFENAC: 256 pairs
- IBUPROFEN: 354 pairs
- NAPROXEN: 302 pairs

## Next Steps

1. Prepare training data with drug features
2. Train multi-view HormoNet model (230-dim input)
3. Evaluate improvement over protein-only model
4. Analyze drug-specific interaction patterns
