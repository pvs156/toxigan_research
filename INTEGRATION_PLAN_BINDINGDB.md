# Integration Plan: BindingDB NSAID Dataset for Training

## Overview

The BindingDB_NSAID dataset has **269 columns**, but we only need a small subset to generate the same **102 features** used in our existing training pipeline.

## Key Differences

### Current Training Data Structure
- **Input**: Drug-receptor pairs with protein sequences and SMILES
- **Features**: 102 dimensions
  - Receptor protein: 51 dims (ESM-2 reduced + AAC + PseAAC)
  - Target protein: 51 dims (same structure)
  - Drug features: 0 dims (currently excluded)

### BindingDB Dataset Structure
- **269 columns** total (mostly metadata)
- **Key columns we need**:
  - `Ligand SMILES` - for drug representation
  - `BindingDB Target Chain Sequence` - for protein representation
  - `Ki (nM)`, `IC50 (nM)`, `Kd (nM)`, `EC50 (nM)` - for binding affinities
  - `BindingDB Ligand Name` - for drug identification
  - `Target Name` - for target identification

## Integration Strategy

### Step 1: Extract Relevant Data
**Script**: `src/prepare_bindingdb_training_data.py`

1. **Parse TSV files** (ignore 260+ metadata columns)
2. **Extract only needed columns**:
   - SMILES strings
   - Protein sequences
   - Binding affinity values (Ki, Kd, IC50, EC50)
3. **Convert affinities to pAff**:
   - Priority: Ki > Kd > IC50 > EC50
   - pAff = -log10(affinity in M)
4. **Generate hashes** for deduplication:
   - `smiles_hash` - unique drug identifier
   - `seq_hash` - unique protein identifier

### Step 2: Generate Features (Same as Existing Pipeline)

**Protein Features (51 dims per protein)**:
1. **ESM-2 embeddings** (1280 dims → reduced to ~30 dims via PCA/linear layer)
2. **AAC (Amino Acid Composition)** - 20 dims
3. **PseAAC (Pseudo Amino Acid Composition)** - 31 dims (currently zeros)
4. **Total**: 51 dims per protein

**For drug-receptor pairs**:
- Use the same protein sequence for both receptor and target
- This gives us: 51 receptor + 51 target = **102 total features**

**Drug Features** (currently excluded):
- Molecular graphs are generated but not included in feature vector
- This matches the current training setup (102 features, not 230)

### Step 3: Create Binary Labels

**Threshold**: pAff > 6.0 (same as existing pipeline)
- pAff > 6.0 → Label = 1 (binding)
- pAff ≤ 6.0 → Label = 0 (non-binding)

### Step 4: Combine with Existing Data

**Script**: `src/combine_training_data.py` (modified)

1. Load existing training data (`pair_features_augmented_with_paff.parquet`)
2. Load BindingDB training data (`outputs/bindingdb_training/samples.parquet`)
3. **Extract features for BindingDB data**:
   - Load protein embeddings from cache
   - Extract AAC and PseAAC features
   - Create receptor and target feature vectors (51 dims each)
4. **Merge datasets**:
   - Combine feature vectors
   - Combine labels
   - Maintain consistent feature structure (102 dims)

## Feature Extraction Process

### For Each BindingDB Sample:

```python
# 1. Get protein sequence
sequence = row['BindingDB Target Chain Sequence']

# 2. Generate protein embedding (if not cached)
embedding = extractor.extract_embedding(sequence)  # ESM-2, 1280 dims
reduced_embedding = reduce_dimensions(embedding)   # → ~30 dims

# 3. Extract AAC features
aac_features = aac(sequence)  # 20 dims

# 4. Extract PseAAC features (stub)
pseaac_features = np.zeros(31)  # 31 dims (currently zeros)

# 5. Combine protein features
protein_features = np.concatenate([
    reduced_embedding,  # ~30 dims
    aac_features,       # 20 dims
    pseaac_features     # 31 dims
])  # Total: 51 dims

# 6. Create receptor and target features (same protein)
receptor_features = protein_features  # 51 dims
target_features = protein_features    # 51 dims

# 7. Combine for model input
input_features = np.concatenate([
    receptor_features,  # 51 dims
    target_features     # 51 dims
])  # Total: 102 dims
```

## Data Flow

```
BindingDB TSV Files (269 columns)
    ↓
Extract: SMILES, Sequence, Affinity
    ↓
Generate: Protein Embeddings, Ligand Graphs
    ↓
Extract: AAC, PseAAC Features
    ↓
Create: 102 Feature Vectors (51 receptor + 51 target)
    ↓
Convert: pAff → Binary Labels
    ↓
Combine: With Existing Training Data
    ↓
Final: Augmented Dataset (102 features, binary labels)
```

## Advantages

1. **More Training Data**: Adds ~1,600 samples from BindingDB
2. **Diverse Targets**: 126 unique protein targets
3. **Real Binding Affinities**: Experimental Ki, Kd, IC50, EC50 values
4. **Consistent Features**: Same 102-feature structure as existing data
5. **No Feature Mismatch**: All data uses identical feature extraction

## Challenges & Solutions

### Challenge 1: Many Columns, Few Needed
**Solution**: Extract only required columns, ignore metadata

### Challenge 2: Missing Protein Sequences
**Solution**: Skip samples without sequences or with sequences < 50 amino acids

### Challenge 3: Inconsistent Affinity Types
**Solution**: Use priority order (Ki > Kd > IC50 > EC50) and convert all to pAff

### Challenge 4: Duplicate Entries
**Solution**: Deduplicate by `smiles_hash` + `seq_hash` combination

### Challenge 5: Feature Consistency
**Solution**: Use same feature extraction pipeline as existing data

## Expected Output

### Dataset Statistics (Estimated)
- **Total samples**: ~3,600 (2,019 existing + ~1,600 BindingDB)
- **Unique drugs**: ~15 (9 existing + 6 BindingDB)
- **Unique targets**: ~130 (existing + 126 BindingDB)
- **Feature dimensions**: 102 (consistent across all samples)
- **Label distribution**: Will depend on pAff threshold

### Files Created
1. `outputs/bindingdb_training/samples.parquet` - Extracted samples
2. `outputs/bindingdb_training/manifest.json` - Metadata and paths
3. `data/interim/pair_features_with_bindingdb.parquet` - Combined dataset

## Next Steps

1. **Run extraction script**:
   ```bash
   python src/prepare_bindingdb_training_data.py
   ```

2. **Combine with existing data**:
   ```bash
   python src/combine_training_data.py --bindingdb_data outputs/bindingdb_training/samples.parquet
   ```

3. **Train model**:
   ```bash
   python src/train_augmented.py --epochs 20 --batch_size 32
   ```

4. **Evaluate**:
   - Compare performance with/without BindingDB data
   - Check feature importance
   - Validate on test set

## Notes

- **Feature dimension**: Always 102 (51 receptor + 51 target)
- **Drug embeddings**: Generated but not included (matches current setup)
- **Protein embeddings**: Cached for efficiency
- **Label threshold**: pAff > 6.0 (configurable)
- **Data quality**: Filter out invalid sequences and affinities






