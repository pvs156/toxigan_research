# Drug and Hormone Analysis Expansion - Quick Summary

## 🎯 What We're Adding

### New Drug:
- **Acetaminophen (Tylenol)** - Making it 7 drugs total (or 9 if keeping all current NSAIDs)

### New Hormone:
- **Testosterone Receptor (AR - Androgen Receptor)** - Male hormone receptor

### Current Hormones (Female):
- **ESR1** (Estrogen Receptor Alpha)
- **ESR2** (Estrogen Receptor Beta)

---

## 📊 What We're Analyzing

### Sex-Dependent Binding Affinities:
- **Male Hormones**: AR (Androgen Receptor)
- **Female Hormones**: ESR1, ESR2 (Estrogen Receptors)

### Key Metrics:
1. **pAff values** per drug vs each hormone
2. **Disproportionity** = difference between male and female hormone binding
3. **Max-to-min differences** per drug
4. **Sex ratio** = Male pAff / Female pAff

---

## 🔬 Hypothesis

**"Greater disproportionity in binding affinity values between male and female hormone receptors indicates more sex-dependent adverse effects."**

### How We'll Test:
1. Calculate pAff for each drug vs Male hormones (AR)
2. Calculate pAff for each drug vs Female hormones (ESR1, ESR2)
3. Compute disproportionity metrics
4. Rank drugs by disproportionity
5. **Future**: Compare with FAERS database (Tanmay's task)

---

## 📁 What We're Creating

### New Scripts:
- `src/analysis/sex_dependent_analysis.py` - Main analysis
- `src/analysis/disproportionity_metrics.py` - Metric calculations
- `scripts/run_sex_analysis.sh` - Execution script

### New Outputs:
- `outputs/sex_analysis/drug_hormone_affinities.csv` - Complete affinity matrix
- `outputs/sex_analysis/disproportionity_metrics.csv` - Disproportionity scores
- `outputs/sex_analysis/visualizations/` - Charts and plots

### FAERS Preparation (for Tanmay):
- `docs/faers_data_spec.md` - Data specification
- `data/external/faers_template.csv` - Template file

---

## 🚀 Implementation Phases

### Phase 1: Add Acetaminophen (1-2 hours)
- Add SMILES: `CC(=O)Nc1ccc(O)cc1`
- Generate molecular graph
- Run predictions

### Phase 2: Add AR Receptor (2-3 hours)
- Fetch AR sequence (UniProt P10275)
- Generate ESM-2 embeddings
- Run predictions for all drugs

### Phase 3: Sex-Dependent Analysis (3-4 hours)
- Compute disproportionity metrics
- Generate visualizations
- Create summary reports

### Phase 4: FAERS Preparation (1-2 hours)
- Create data specification
- Create template files
- Document for Tanmay

**Total Time**: ~8-13 hours

---

## 📊 Expected Output Example

### Drug-Hormone Affinity Matrix:
```
Drug          | AR (Male) | ESR1 (Female) | ESR2 (Female) | Disproportionity
--------------|-----------|---------------|---------------|------------------
ibuprofen     | 6.2       | 5.8           | 5.9           | 0.15
naproxen      | 6.5       | 6.1           | 6.2           | 0.12
acetaminophen | 5.5       | 5.3           | 5.4           | 0.10
...
```

### Disproportionity Ranking:
```
Rank | Drug          | Disproportionity | Interpretation
-----|---------------|------------------|------------------
1    | [Drug]        | 0.25             | High sex-dependent risk
2    | [Drug]        | 0.20             | Moderate sex-dependent risk
...
```

---

## ✅ Success Criteria

1. ✅ Acetaminophen added and predictions generated
2. ✅ AR receptor added and predictions generated
3. ✅ Sex-dependent analysis complete with:
   - Affinity matrix
   - Disproportionity metrics
   - Visualizations
4. ✅ FAERS preparation framework ready

---

## 📝 Next Steps (After Implementation)

1. **Tanmay's Task**: Collect FAERS data for 7 drugs (ages 5-100)
2. **Future**: Compare predictions with FAERS (correlation analysis)
3. **Future**: Refine model if needed based on FAERS comparison

---

**See `EXPANSION_PLAN.md` for detailed implementation plan.**








