# Drug and Hormone Analysis Expansion - Implementation Plan

## 📋 Overview

This plan outlines the expansion of the ToxiGAN pipeline to:
1. Add acetaminophen (Tylenol) to the drug list
2. Include testosterone as a male hormone receptor
3. Organize pAff values by drug with sex-dependent analysis
4. Prepare for FAERS database comparison (Tanmay's task)

---

## 🎯 Current State

### Current Drugs (8 NSAIDs):
1. ibuprofen
2. naproxen
3. aspirin
4. celecoxib
5. diclofenac
6. indomethacin
7. meloxicam
8. piroxicam

### Current Hormones/Receptors:
- **ESR1** (Estrogen Receptor Alpha) - Female hormone receptor
- **ESR2** (Estrogen Receptor Beta) - Female hormone receptor

### Current Output:
- Binding affinity predictions (pAff) for drug-receptor pairs
- Predictions stored in CSV/Parquet format

---

## 📊 Requirements Breakdown

### Phase 1: Drug Expansion
**Goal**: Add acetaminophen to make 7 drugs total (or 9 if keeping all)

**Tasks**:
1. ✅ Add acetaminophen SMILES to drug list
2. ✅ Generate molecular graph for acetaminophen
3. ✅ Run inference for acetaminophen vs all receptors
4. ✅ Update drug manifest and cache

**Files to Modify**:
- `src/run_step5.py` - Add acetaminophen to `NSAID_DRUGS`
- `src/run_inference.py` - Ensure acetaminophen is processed
- Any validation scripts

**Acetaminophen SMILES**: `CC(=O)Nc1ccc(O)cc1`

---

### Phase 2: Hormone Expansion
**Goal**: Add testosterone receptor (AR - Androgen Receptor) as male hormone

**Tasks**:
1. ✅ Get testosterone receptor (AR) protein sequence
2. ✅ Add AR to `TARGET_RECEPTORS` dictionary
3. ✅ Generate ESM-2 embeddings for AR
4. ✅ Run predictions for all drugs vs AR
5. ✅ Organize results by sex (Male: AR, Female: ESR1/ESR2)

**Files to Modify**:
- `src/run_step5.py` - Add AR to `TARGET_RECEPTORS`
- `src/run_inference.py` - Process AR receptor
- Create new analysis scripts for sex-dependent analysis

**Androgen Receptor (AR) Sequence**: 
- Need to fetch from UniProt (P10275) or use canonical sequence

---

### Phase 3: Sex-Dependent Analysis
**Goal**: Organize pAff values per drug with male vs female hormone differences

**Tasks**:
1. ✅ Create analysis script to compute:
   - pAff for each drug vs Male hormones (AR)
   - pAff for each drug vs Female hormones (ESR1, ESR2)
   - Max-to-min differences per drug
   - Disproportionity metrics

2. ✅ Generate visualization:
   - Heatmap: Drug × Hormone (Male vs Female)
   - Bar charts: Disproportionity per drug
   - Scatter plots: Male pAff vs Female pAff

3. ✅ Create summary tables:
   - Per-drug summary with max/min/mean pAff
   - Sex-dependent difference metrics
   - Ranking by disproportionity

**New Files to Create**:
- `src/analysis/sex_dependent_analysis.py` - Main analysis script
- `src/analysis/disproportionity_metrics.py` - Metric calculations
- `scripts/run_sex_analysis.sh` - Execution script

**Output Files**:
- `outputs/sex_analysis/drug_hormone_affinities.csv`
- `outputs/sex_analysis/disproportionity_metrics.csv`
- `outputs/sex_analysis/sex_dependent_summary.json`
- `outputs/sex_analysis/visualizations/` (heatmaps, bar charts, etc.)

---

### Phase 4: FAERS Integration Preparation
**Goal**: Prepare data structure for FAERS database comparison (Tanmay's task)

**Tasks**:
1. ✅ Create data schema for FAERS integration:
   - Drug name mapping
   - Adverse event categories
   - Age group stratification (5-100 years)
   - Sex-specific adverse effects

2. ✅ Create template for FAERS data:
   - Expected columns
   - Data format specification
   - Validation rules

3. ✅ Create comparison framework:
   - Function to match predictions with FAERS data
   - Correlation calculation functions
   - Statistical testing framework

**New Files to Create**:
- `src/analysis/faers_integration.py` - FAERS data loading and matching
- `src/analysis/correlation_analysis.py` - Prediction vs FAERS correlation
- `docs/faers_data_spec.md` - Data specification for Tanmay
- `data/external/faers_template.csv` - Template file

**Note**: Actual FAERS data collection is Tanmay's task

---

## 🔬 Hypothesis: Sex-Dependent Adverse Effects

### Hypothesis Statement:
**"Greater disproportionity in binding affinity values between male and female hormone receptors indicates more sex-dependent adverse effects."**

### Metrics to Compute:

1. **Disproportionity Score**:
   ```
   Disproportionity = |max(Male_pAff) - max(Female_pAff)| / mean(all_pAff)
   ```

2. **Sex Ratio**:
   ```
   Sex_Ratio = max(Male_pAff) / max(Female_pAff)
   ```

3. **Range Difference**:
   ```
   Range_Diff = (max(Male_pAff) - min(Male_pAff)) - (max(Female_pAff) - min(Female_pAff))
   ```

4. **Coefficient of Variation (CV)**:
   ```
   CV_Male = std(Male_pAff) / mean(Male_pAff)
   CV_Female = std(Female_pAff) / mean(Female_pAff)
   Disproportionity_CV = |CV_Male - CV_Female|
   ```

---

## 📁 File Structure Changes

```
toxigan/
├── src/
│   ├── analysis/                    # NEW
│   │   ├── __init__.py
│   │   ├── sex_dependent_analysis.py
│   │   ├── disproportionity_metrics.py
│   │   ├── faers_integration.py
│   │   └── correlation_analysis.py
│   ├── run_step5.py                 # MODIFY: Add acetaminophen
│   └── run_inference.py             # MODIFY: Add AR receptor
├── outputs/
│   ├── sex_analysis/                 # NEW
│   │   ├── drug_hormone_affinities.csv
│   │   ├── disproportionity_metrics.csv
│   │   ├── sex_dependent_summary.json
│   │   └── visualizations/
│   └── faers_preparation/            # NEW (for Tanmay)
│       ├── faers_template.csv
│       └── data_spec.md
├── data/
│   └── external/
│       └── faers_template.csv       # NEW
├── scripts/
│   └── run_sex_analysis.sh          # NEW
└── docs/
    └── faers_data_spec.md           # NEW
```

---

## 🚀 Implementation Steps

### Step 1: Add Acetaminophen (1-2 hours)
1. Update `src/run_step5.py` with acetaminophen SMILES
2. Run ligand feature extraction for acetaminophen
3. Run inference for acetaminophen vs all receptors
4. Verify results

### Step 2: Add Testosterone Receptor (2-3 hours)
1. Fetch AR protein sequence from UniProt
2. Add AR to `TARGET_RECEPTORS` in `src/run_step5.py`
3. Generate ESM-2 embeddings for AR
4. Run predictions for all drugs vs AR
5. Verify results

### Step 3: Sex-Dependent Analysis (3-4 hours)
1. Create `src/analysis/sex_dependent_analysis.py`
2. Implement disproportionity metrics
3. Generate summary tables and visualizations
4. Create execution script
5. Test and validate

### Step 4: FAERS Preparation (1-2 hours)
1. Create FAERS data specification document
2. Create template CSV file
3. Create integration framework (placeholder)
4. Document for Tanmay

---

## 📊 Expected Outputs

### 1. Drug-Hormone Affinity Matrix
```
Drug          | AR (Male) | ESR1 (Female) | ESR2 (Female) | Disproportionity
--------------|-----------|---------------|---------------|------------------
ibuprofen     | 6.2       | 5.8           | 5.9           | 0.15
naproxen      | 6.5       | 6.1           | 6.2           | 0.12
aspirin       | 5.9       | 5.7           | 5.8           | 0.08
...
acetaminophen | 5.5       | 5.3           | 5.4           | 0.10
```

### 2. Disproportionity Ranking
```
Rank | Drug          | Disproportionity | Sex_Ratio | Interpretation
-----|---------------|------------------|-----------|------------------
1    | [Drug]        | 0.25             | 1.15      | High sex-dependent risk
2    | [Drug]        | 0.20             | 1.10      | Moderate sex-dependent risk
...
```

### 3. Visualizations
- Heatmap: Drug × Hormone (color-coded by pAff)
- Bar chart: Disproportionity per drug
- Scatter plot: Male pAff vs Female pAff
- Box plots: Distribution of pAff by sex

---

## 🔍 Validation & Testing

### Unit Tests:
- ✅ Acetaminophen SMILES parsing
- ✅ AR sequence validation
- ✅ Disproportionity metric calculations
- ✅ Data aggregation functions

### Integration Tests:
- ✅ End-to-end pipeline with new drugs/hormones
- ✅ Sex-dependent analysis script execution
- ✅ Output file generation and validation

### Data Validation:
- ✅ All drugs have predictions for all hormones
- ✅ No missing values in key metrics
- ✅ Disproportionity scores are within expected range

---

## 📝 Documentation Updates

1. **README.md**: Update drug list and hormone list
2. **PROJECT_BRIEF.md**: Add expansion section
3. **docs/sex_dependent_analysis.md**: New documentation
4. **docs/faers_data_spec.md**: FAERS integration guide

---

## ⚠️ Dependencies & Considerations

### New Dependencies:
- None (using existing libraries)

### Data Requirements:
- AR protein sequence (UniProt P10275)
- Acetaminophen SMILES: `CC(=O)Nc1ccc(O)cc1`

### Computational Requirements:
- Additional inference runs: ~9 drugs × 3 receptors = 27 predictions
- Analysis script: Minimal compute
- Visualization generation: Standard matplotlib/seaborn

---

## 🎯 Success Criteria

1. ✅ Acetaminophen added and predictions generated
2. ✅ AR receptor added and predictions generated
3. ✅ Sex-dependent analysis script produces:
   - Complete affinity matrix
   - Disproportionity metrics
   - Visualizations
4. ✅ FAERS preparation framework ready
5. ✅ All outputs validated and documented

---

## 📅 Estimated Timeline

- **Phase 1 (Acetaminophen)**: 1-2 hours
- **Phase 2 (AR Receptor)**: 2-3 hours
- **Phase 3 (Sex Analysis)**: 3-4 hours
- **Phase 4 (FAERS Prep)**: 1-2 hours
- **Testing & Documentation**: 1-2 hours

**Total**: ~8-13 hours

---

## 🔄 Next Steps (After Implementation)

1. **FAERS Data Collection** (Tanmay's task):
   - Collect adverse effects for 7 drugs
   - Age range: 5-100 years
   - Sex-specific adverse effects

2. **Correlation Analysis** (Future):
   - Compare predictions with FAERS data
   - Calculate correlation coefficients
   - Statistical significance testing

3. **Model Refinement** (Future):
   - If correlation is weak, refine model
   - Add sex-specific features
   - Retrain with sex-stratified data

---

## 📌 Notes

- Acetaminophen is NOT an NSAID (it's an analgesic), but it's included for comparison
- AR (Androgen Receptor) is the primary testosterone receptor
- Disproportionity metrics are experimental and may need refinement
- FAERS integration is prepared but not implemented (Tanmay's task)

---

**Status**: Ready for Implementation ✅








