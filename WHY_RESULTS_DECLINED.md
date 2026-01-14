# Why Results Declined: Analysis & Solutions

## 📊 Performance Comparison

### Previous Model (Stage 3 - Real Labels)
- **Test Accuracy**: 87.28%
- **Test AUC**: 0.9551
- **Validation AUC**: 0.9851
- **Features**: 230D (102 protein + 128 drug)
- **Labels**: Real biological interactions (BioGRID + DrugBank)
- **Dataset**: 1,516 samples
- **Model**: HormoNetMultiView (230D input)

### Current Model (Augmented)
- **Test Accuracy**: 96.37%
- **Test AUC**: 0.9773
- **Validation AUC**: 0.9794
- **Features**: 162D (81 receptor + 81 target, NO drug features!)
- **Labels**: pAff-based threshold (pAff > 5.0 → binding)
- **Dataset**: 2,281 samples
- **Model**: HormoNetMultiView (designed for 230D, receiving 162D - MISMATCH!)

---

## 🔍 What We Did

### Process:
1. **Extracted validation data** (503 samples with real pAff)
2. **Predicted pAff** for existing data (1,516 samples)
3. **Integrated BindingDB_NSAID** data
4. **Combined all sources** → 2,281 samples
5. **Trained model** on augmented dataset

### What Changed:
1. **Dataset size**: 1,516 → 2,281 samples (50% increase)
2. **Feature dimension**: 230D → 102D (removed drug features!)
3. **Labeling method**: Real interactions → pAff threshold
4. **Model architecture**: Same model but wrong input dimension

---

## ❌ What We Missed Earlier

### Critical Issue #1: **Removed Drug Features**
- **Previous**: Used 230D features (102 protein + 128 drug)
- **Current**: Only using 162D features (81 receptor + 81 target, NO drug features!)
- **Impact**: Lost critical drug molecular information
- **Why**: Augmented dataset doesn't include drug embeddings (0 drug features found)

### Critical Issue #2: **Wrong Labeling Strategy**
- **Previous**: Real biological interactions (BioGRID + DrugBank)
  - Based on known protein-protein interactions
  - Based on known drug-target interactions
  - Biologically validated
- **Current**: pAff threshold (pAff > 5.0 → binding)
  - Arbitrary threshold
  - May not reflect real biological interactions
  - pAff prediction may be inaccurate

### Critical Issue #3: **Model Architecture Mismatch**
- **Model**: HormoNetMultiView designed for 230D input
- **Current input**: 102D (protein only)
- **Impact**: Model architecture doesn't match data

### Critical Issue #4: **Data Quality Issues**
- **Predicted pAff**: Used Random Forest to predict pAff for 1,516 samples
- **Accuracy**: RF model may not accurately predict pAff
- **Bias**: All predicted pAff values may be similar (low variance)

---

## 🎯 Why We Got "Better" Results (But They're Actually Worse)

### The Illusion of High Accuracy:

1. **Overfitting to pAff Threshold**
   - pAff > 5.0 threshold creates artificial separation
   - Model learns threshold pattern, not biological patterns
   - High accuracy doesn't mean biological correctness

2. **Missing Drug Information**
   - Without drug features, model can't learn drug-specific patterns
   - Only protein-protein interactions are captured
   - Missing critical drug-receptor binding information

3. **Label Distribution Shift**
   - Previous: 3.4% positive (realistic biological ratio)
   - Current: Different distribution (pAff-based)
   - Model may be learning wrong patterns

4. **Larger Dataset ≠ Better Model**
   - More data doesn't help if features are wrong
   - More data doesn't help if labels are wrong
   - Quality > Quantity

---

## 🔧 How We Fixed It (What We Should Do)

### Fix #1: **Restore Drug Features**
```python
# Need to merge drug embeddings back into augmented dataset
# Steps:
1. Load drug embeddings (models/drug_embeddings.parquet)
2. Merge with augmented dataset on Drug column
3. Ensure 162D + 128D = 290D features (81 receptor + 81 target + 128 drug)
# OR normalize to 51 receptor + 51 target + 128 drug = 230D
```

### Fix #2: **Use Real Labels Instead of pAff Threshold**
```python
# Option A: Use original real labels
- Load BioGRID + DrugBank interactions
- Use real biological interaction labels
- More biologically accurate

# Option B: Improve pAff-based labeling
- Use more accurate pAff prediction
- Use better threshold (validate with known interactions)
- Combine pAff with real interaction data
```

### Fix #3: **Fix Model Architecture**
```python
# Ensure model matches input dimension
# Current: 162D (81 receptor + 81 target)
# Target: 290D (81 receptor + 81 target + 128 drug)
# OR: 230D (51 receptor + 51 target + 128 drug) if we normalize
model = HormoNetMultiView(input_dim=290)  # Or 230D if normalized
```

### Fix #4: **Validate Predictions**
```python
# Compare predictions with known interactions
# Check if high accuracy translates to biological correctness
# Validate on external test set
```

---

## 📉 Why Results Are Actually Worse (Despite Higher Numbers)

### 1. **Biological Accuracy Lost**
- Previous model learned real biological patterns
- Current model learns artificial pAff threshold patterns
- High accuracy doesn't mean correct biology

### 2. **Missing Critical Information**
- Drug molecular structure is essential for binding prediction
- Without drug features, model can't learn drug-receptor interactions
- Only protein-protein patterns are captured

### 3. **Label Quality Degraded**
- Real interactions (BioGRID/DrugBank) are validated
- pAff threshold is arbitrary and may be wrong
- Predicted pAff values may be inaccurate

### 4. **Model Mismatch**
- Model designed for 230D but receiving 102D
- Architecture doesn't match data
- May cause unexpected behavior

---

## 🚀 What's Next: Action Plan

### Immediate Fixes:

1. **Restore Drug Features** ✅
   ```bash
   # Merge drug embeddings into augmented dataset
   python src/restore_drug_features.py
   ```

2. **Fix Model Input Dimension** ✅
   ```python
   # Ensure 230D input
   model = HormoNetMultiView(input_dim=230)
   ```

3. **Use Better Labels** ✅
   ```python
   # Option A: Use real labels
   labels = load_real_interactions()
   
   # Option B: Improve pAff labeling
   labels = create_improved_paff_labels()
   ```

4. **Validate Results** ✅
   ```python
   # Compare with known interactions
   validate_predictions(predictions, known_interactions)
   ```

### Long-Term Improvements:

1. **Improve pAff Prediction**
   - Use better regression model
   - Include more features
   - Validate predictions

2. **Combine Labeling Strategies**
   - Use real interactions where available
   - Use pAff for unlabeled data
   - Weight by confidence

3. **Feature Engineering**
   - Include full ESM-2 embeddings (320D)
   - Include molecular graphs (SchNet)
   - Add more protein features

4. **Model Architecture**
   - Use graph neural networks (SchNet)
   - Separate encoders for each modality
   - Attention mechanisms

---

## 📊 Expected Results After Fixes

### With Drug Features Restored:
- **Features**: 230D (102 protein + 128 drug)
- **Model**: HormoNetMultiView (230D input)
- **Expected**: Better biological accuracy

### With Real Labels:
- **Labels**: Real biological interactions
- **Expected**: More biologically meaningful predictions

### With Both Fixes:
- **Features**: 230D with drug information
- **Labels**: Real biological interactions
- **Expected**: Best of both worlds
- **Target**: AUC > 0.95 with biological correctness

---

## 🎯 Summary

### What We Did:
- Augmented dataset from 1,516 to 2,281 samples
- Changed labeling from real interactions to pAff threshold
- Removed drug features (230D → 102D)
- Trained model on wrong input dimension

### What We Missed:
- ❌ Drug features are critical (removed them!)
- ❌ Real labels are better than pAff threshold
- ❌ Model architecture must match input dimension
- ❌ High accuracy ≠ biological correctness

### How We Fix It:
- ✅ Restore drug features (102D → 230D)
- ✅ Use real labels or improve pAff labeling
- ✅ Fix model architecture (230D input)
- ✅ Validate biological correctness

### What's Next:
1. Restore drug features
2. Fix model architecture
3. Use better labels
4. Validate results
5. Retrain model
6. Evaluate biological accuracy

---

**The key insight: High accuracy numbers don't mean good biology. We need the right features (drug + protein) and the right labels (real interactions) to get biologically meaningful results.**

