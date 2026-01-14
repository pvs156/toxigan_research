# Phase 2 Complete: Androgen Receptor (AR) Added ✅

## Summary

Phase 2 has been successfully completed! The Androgen Receptor (AR) has been added as a male hormone receptor, and predictions have been generated for all 9 drugs vs AR.

---

## ✅ What Was Done

### 1. Added AR to Target Receptors
- **File Modified**: `src/run_step5.py`
- **Change**: Added AR to `TARGET_RECEPTORS` dictionary
- **Sequence**: Fetched from UniProt P10275 (920 amino acids)
- **Type**: Male hormone receptor (testosterone receptor)

### 2. Generated ESM-2 Embedding
- **Output**: `outputs/phase2_ar/protein_cache/fe4576894bef09383cfae98da96cd1e2c2599c56.npz`
- **Embedding Shape**: (320,)
- **Status**: ✅ Successfully generated

### 3. Generated Predictions
- **Drugs Tested**: All 9 drugs (8 NSAIDs + acetaminophen)
- **Output File**: `outputs/phase2_ar/all_drugs_vs_ar_predictions.csv`

---

## 📊 Results

### All Drugs vs AR Binding Affinities

| Drug          | Predicted pAff | Predicted Ki (nM) | Binding Strength |
|---------------|---------------|-------------------|------------------|
| ibuprofen     | 0.008         | 9.82 × 10⁸        | Very weak        |
| naproxen      | 0.008         | 9.81 × 10⁸        | Very weak        |
| aspirin       | 0.005         | 9.90 × 10⁸        | Very weak        |
| celecoxib     | 0.006         | 9.87 × 10⁸        | Very weak        |
| diclofenac    | 0.008         | 9.83 × 10⁸        | Very weak        |
| indomethacin  | 0.007         | 9.83 × 10⁸        | Very weak        |
| meloxicam     | 0.003         | 9.93 × 10⁸        | Very weak        |
| piroxicam     | 0.003         | 9.93 × 10⁸        | Very weak        |
| acetaminophen | 0.006         | 9.86 × 10⁸        | Very weak        |

**Note**: All drugs show very weak binding to AR (pAff < 0.01), which is expected as these drugs are not known to directly bind to androgen receptors.

---

## 📁 Files Created

1. **`outputs/phase2_ar/all_drugs_vs_ar_predictions.csv`**
   - Complete predictions for all 9 drugs vs AR

2. **`outputs/phase2_ar/protein_cache/fe4576894bef09383cfae98da96cd1e2c2599c56.npz`**
   - Cached ESM-2 embedding for AR receptor

3. **`outputs/phase2_ar/phase2_log.txt`**
   - Detailed execution log

4. **`run_phase2_ar.py`**
   - Script for Phase 2 execution

---

## 🔄 Updated Receptor List

The receptor list now includes **3 receptors**:

1. **ESR1** (Estrogen Receptor Alpha) - Female hormone receptor
2. **ESR2** (Estrogen Receptor Beta) - Female hormone receptor
3. **AR** (Androgen Receptor) - Male hormone receptor ← NEW

---

## ✅ Phase 2 Status: COMPLETE

- ✅ AR receptor added to target receptors
- ✅ ESM-2 embedding generated for AR
- ✅ Predictions generated for all 9 drugs vs AR
- ✅ Results saved and documented

---

## 🚀 Next Steps: Phase 3

Phase 3 will create sex-dependent analysis:
- Compute disproportionity metrics (Male vs Female hormone binding)
- Generate visualizations (heatmaps, bar charts, scatter plots)
- Create summary reports with sex-dependent rankings

---

**Phase 2 completed successfully!** 🎉








