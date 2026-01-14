# Stage 5: NSAID Inference Results

This directory contains the results of NSAID binding affinity predictions using the trained GNN model.

## Files Generated

### `predictions.csv`
Individual predictions for each drug-target pair with columns:
- **Drug**: NSAID drug name (e.g., Celecoxib, Ibuprofen)
- **Target**: Target protein name (e.g., Carbonic anhydrase 2)
- **Predicted_pAff**: Predicted binding affinity (-log10(Kd/Ki/IC50 in M))
- **Representation_Type**: Molecular representation used (3D_GRAPH, 2D_FINGERPRINT)
- **SMILES**: Canonical SMILES string of the ligand
- **Sequence**: Protein sequence

### `summary_report.json`
Aggregate statistics and analysis:
- **total_predictions**: Number of predictions generated
- **unique_drugs**: Number of unique NSAID compounds
- **unique_targets**: Number of unique protein targets
- **pAff_statistics**: Mean, std, min, max, median of predicted affinities
- **representation_distribution**: Count of 3D vs 2D representations used
- **top_predictions**: Top 10 highest predicted affinities
- **drug_statistics**: Per-drug prediction statistics
- **target_statistics**: Per-target prediction statistics

### `run_log.txt`
Detailed execution log including:
- Configuration parameters
- Data loading statistics
- Model loading status
- Inference progress
- Error messages (if any)

## Expected Results

The inference pipeline should generate predictions for NSAID molecules against various protein targets, particularly:

- **COX enzymes** (PTGS1, PTGS2): Primary NSAID targets
- **Carbonic anhydrases**: Secondary targets for some NSAIDs
- **Other proteins**: Additional targets found in BindingDB

### Typical pAff Range
- **Strong binding**: pAff > 8.0 (< 10 nM)
- **Moderate binding**: pAff 6.0-8.0 (10 nM - 1 μM)  
- **Weak binding**: pAff < 6.0 (> 1 μM)

### Representation Types
- **3D_GRAPH**: Full 3D molecular graph with atomic coordinates
- **2D_FINGERPRINT**: Morgan fingerprint fallback for failed 3D conformers

## Usage

To regenerate these results:

```bash
bash run_inference.sh
```

Or with custom parameters:

```bash
python src/run_inference.py \
    --model-path outputs/model_step/best_model.pt \
    --nsaid-dir C:/Users/Asus/Downloads/Bindingdb_NSAID \
    --output-dir outputs/inference_nsaid \
    --batch-size 16 \
    --device auto
```

## Quality Control

The inference pipeline automatically:
- ✅ Validates model checkpoint loading
- ✅ Checks for cached protein/ligand features
- ✅ Handles missing features gracefully
- ✅ Uses appropriate molecular representations
- ✅ Logs prediction statistics and errors

## Troubleshooting

**No predictions generated**: Ensure Stages 1-4 have been completed and cached features exist.

**Model loading errors**: Verify the model checkpoint path and compatibility.

**NSAID data not found**: Check that the BindingDB NSAID directory path is correct.

**Memory issues**: Reduce batch size or use CPU instead of GPU.




