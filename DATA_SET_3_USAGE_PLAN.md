# Data Set 3 Usage Plan

## 📋 Current Situation

The `data/data_set_3` folder contains **12 validation affinity files** with experimental binding affinity data from BindingDB. These files are labeled as "Validation_Affinities" which typically suggests they're for validation/testing.

## 🎯 Two Possible Approaches

### **Option 1: Use for Training (Augment Training Set)**
- **What**: Extract all binding affinity data from validation files and add to training dataset
- **Pros**: 
  - More training data = potentially better model
  - 516 additional binding affinity measurements
  - Covers 6 different hormone receptors
- **Cons**:
  - These are labeled as "validation" data
  - May reduce available validation/test data
- **Use Case**: When you want to maximize training data

### **Option 2: Use for Validation/Testing (Keep Separate)**
- **What**: Keep validation files separate and use them to evaluate model performance
- **Pros**:
  - Clean separation between training and validation
  - Can evaluate model on unseen experimental data
  - Standard practice in ML
- **Cons**:
  - Less training data
  - Model may not see these receptor types during training
- **Use Case**: When you want to properly validate model performance

## 🔄 Recommended Approach: **Hybrid**

### **Step 1: Extract Training Data from Validation Files**
- Parse all 12 TSV files
- Extract SMILES, protein sequences, and binding affinities
- Convert affinities to pAff (negative log10)
- Generate protein embeddings and ligand graphs
- Create training dataset compatible with existing pipeline

### **Step 2: Create Test Dataset (9 Drugs × 6 Receptors)**
- Use 9 drugs (8 NSAIDs + acetaminophen)
- Use 6 receptors:
  1. **ESR1** (Estrogen Receptor Alpha) - we have
  2. **ESR2** (Estrogen Receptor Beta) - we have
  3. **AR** (Androgen Receptor) - we have
  4. **PR** (Progesterone Receptor) - from validation files
  5. **ERRγ** (Estrogen-Related Receptor gamma) - from validation files
  6. **SHBG** (Sex hormone-binding globulin) - from validation files
- Generate 54 test samples (9 × 6)
- Use trained model to make predictions

### **Step 3: Train Model with Augmented Data**
- Combine existing training data with extracted validation data
- Train model on combined dataset
- Evaluate on test dataset (9 drugs × 6 receptors)

## 📊 What We'll Extract

### **From Validation Files:**
- **Total Samples**: ~516 binding affinity measurements
- **Receptors**: 6 different hormone receptors
- **Ligands**: Various compounds (not just our 9 drugs)
- **Affinity Types**: Ki, IC50, Kd, EC50 (all in nM)

### **For Test Dataset:**
- **9 Drugs**: ibuprofen, naproxen, aspirin, celecoxib, diclofenac, indomethacin, meloxicam, piroxicam, acetaminophen
- **6 Receptors**: ESR1, ESR2, AR, PR, ERRγ, SHBG
- **54 Combinations**: All drug-receptor pairs

## ✅ Next Steps

1. **Extract Training Data** (from validation files)
   - Parse TSV files
   - Extract SMILES, sequences, affinities
   - Generate embeddings and graphs
   - Create training dataset

2. **Create Test Dataset** (9 drugs × 6 receptors)
   - Get receptor sequences
   - Generate embeddings and graphs
   - Create test samples

3. **Train Model** (with augmented data)
   - Combine training datasets
   - Train model
   - Evaluate on test dataset

4. **Make Predictions** (on test dataset)
   - Use trained model
   - Predict binding affinities
   - Generate results

## 🤔 Questions to Consider

1. **Do you want to use validation files for training?**
   - Yes → Augment training set
   - No → Keep separate for validation

2. **What's the priority?**
   - More training data → Use for training
   - Better validation → Keep separate

3. **Do you want to test on 9 drugs × 6 receptors?**
   - Yes → Create test dataset
   - No → Use existing test setup

## 💡 Recommendation

**Use validation files for training** because:
- You explicitly asked to use them for training
- More training data typically improves model performance
- The 516 samples cover diverse receptors and ligands
- We can still create a separate test dataset (9 drugs × 6 receptors)

**Then create test dataset** with:
- 9 drugs (your NSAIDs + acetaminophen)
- 6 receptors (ESR1, ESR2, AR, PR, ERRγ, SHBG)
- 54 predictions total

This gives you:
- ✅ More training data (augmented with validation files)
- ✅ Comprehensive test dataset (9 drugs × 6 receptors)
- ✅ Better model performance (more training data)
- ✅ Complete predictions (all drug-receptor combinations)

---

**Should I proceed with this approach?**








