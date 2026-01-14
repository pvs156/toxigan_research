# Stage 1B Specification: Pairwise Feature Assembly

## Overview
This milestone combines hormone-receptor (ESR1/ESR2) and drug-target protein features into unified "pairwise" feature tables for HormoNet modeling. Each row represents one receptor-target interaction with concatenated feature vectors.

## Key Inputs
1. `protein_features.parquet` - Individual protein features from Stage 1A (245 proteins)
2. `ESR_pairs_from_drug_targets.csv` - Receptor × target mapping (1,516 pairs)

## Key Outputs

### Data Files
- `data/raw/ESR_pairs_from_drug_targets.csv` - Pairing of ESR receptors with drug targets
- `data/interim/pair_features.parquet` - Combined receptor-target feature vectors (1,516 rows)
- `data/interim/pair_summary.md` - Statistical summary and quality metrics

### Feature Structure
Each row contains:
- **Metadata (5 columns):** Receptor_Gene, Receptor_UniProt, Drug, Target_Gene, Target_UniProt
- **Receptor features (51 columns):** 
  - `rec_aac_A...rec_aac_Y` (20 AAC features)
  - `rec_pseaac_0...rec_pseaac_29` (30 PseAAC stubs)
  - `rec_length` (sequence length)
- **Target features (51 columns):**
  - `tar_aac_A...tar_aac_Y` (20 AAC features)
  - `tar_pseaac_0...tar_pseaac_29` (30 PseAAC stubs)
  - `tar_length` (sequence length)

**Total:** 107 columns per row

## Implementation

### 1. ESR Pairs Generation
Creates mapping of 2 ESR receptors (ESR1, ESR2) to 243 unique drug targets across 5 NSAIDs, excluding ESR receptors as targets to avoid self-pairing.

### 2. Feature Merging
The assembly script:
1. Loads protein features and ESR pairs
2. Splits features into receptor and target copies
3. Prefixes columns with `rec_` or `tar_`
4. Merges on UniProt IDs (left join to preserve all pairs)
5. Validates completeness (no missing values)

### 3. Quality Control
- Verifies AAC normalization (sum ≈ 1.0 for each protein)
- Checks for missing values (0 expected)
- Generates distribution statistics by drug and receptor

## Usage

```bash
# Generate pairwise features
python -m src.assembly.pairwise_features
```

## Output Statistics

| Metric | Value |
|--------|-------|
| Total pairs | 1,516 |
| Receptors | 2 (ESR1, ESR2) |
| Unique targets | 243 proteins |
| Drugs | 5 NSAIDs |
| Feature dimensions | 100 (50 + 50) |
| Completeness | 100% (0 missing) |

**Distribution:**
- ASPIRIN: 330 pairs
- CELECOXIB: 274 pairs
- DICLOFENAC: 256 pairs
- IBUPROFEN: 354 pairs
- NAPROXEN: 302 pairs

Each receptor (ESR1, ESR2) appears in 758 pairs.

## Acceptance Criteria

✅ All criteria met:
- [x] `pair_features.parquet` exists and readable
- [x] Contains `rec_*` and `tar_*` feature columns
- [x] 1,516 rows (2 receptors × 758 target combinations)
- [x] No missing feature values
- [x] AAC vectors sum to 1.0
- [x] `pair_summary.md` with EDA statistics

## Next Steps

With pairwise features ready, Stage 1C can:
- Normalize/standardize feature vectors
- Split data into train/test sets
- Build HormoNet model architecture
- (Optional) Add drug SMILES embeddings
- (Optional) Replace PseAAC stubs with real features




















