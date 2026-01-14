# Did We Use BindingDB Dataset? - Answer

## Yes, We Did Use BindingDB Dataset

### Summary

**BindingDB data WAS included in the final training dataset.**

### Details

1. **BindingDB Training Data Extracted**
   - We created a script (`src/prepare_bindingdb_training_data.py`) that extracted data from the BindingDB_NSAID dataset
   - This script parsed 7 TSV files from `data/Bindingdb_NSAID/`
   - It extracted 262 samples with SMILES, protein sequences, and binding affinities
   - The data was saved to `outputs/bindingdb_training/samples.parquet`

2. **BindingDB Data Combined with Other Sources**
   - We used `src/combine_all_training_data.py` to combine all data sources
   - The script successfully loaded and merged BindingDB data
   - BindingDB data was included in the final combined dataset

3. **Final Training Dataset Composition**
   - **Total samples**: 2,281
   - **Existing data** (original): 1,516 samples (66.5%)
   - **Validation data** (data_set_3): 503 samples (22.1%)
   - **BindingDB data**: 262 samples (11.5%)

### What BindingDB Data Contains

- **262 samples** extracted from BindingDB_NSAID TSV files
- Contains drug-receptor pairs with binding affinity measurements
- Converted to pAff values (negative log10 of binding affinity)
- Generated protein embeddings and ligand graphs
- **Important finding**: Only 1 hormone receptor entry (Androgen receptor with Indomethacin)
- Most targets are enzymes (COX-1/COX-2, carbonic anhydrases), not hormone receptors

### Why This Matters

Even though we included BindingDB data, it has limited value for hormone receptor training because:
- Only 1 hormone receptor entry (AR)
- Missing ESR1, ESR2, PR, ERRg, SHBG
- Most data is for enzyme targets, not hormone receptors

However, the 262 samples still contribute to the overall training dataset diversity and help the model learn general protein-ligand interaction patterns.

---

## Conclusion

**Yes, we did use the BindingDB dataset.** It contributed 262 samples (11.5%) to the final training dataset of 2,281 samples. However, it has limited hormone receptor coverage, so its contribution to hormone receptor-specific learning is minimal.


