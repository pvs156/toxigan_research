# Data Set 3 Analysis: Validation Affinity Files

## 📋 Overview

The `data/data_set_3` folder contains **12 TSV files** with experimental binding affinity data from **BindingDB**. These files are validation datasets for different protein-ligand complexes, primarily focused on hormone receptors.

---

## 📊 File Summary

### Total Statistics
- **Total Files**: 12
- **Total Rows**: 516 binding affinity measurements
- **Unique Targets**: 6 different hormone receptors
- **Affinity Types**: Ki (nM), IC50 (nM), Kd (nM), EC50 (nM)

---

## 🔬 File Details

### 1. **1F5F-DHT_Validation_Affinities.tsv**
- **PDB ID**: 1F5F
- **Ligand**: DHT (Dihydrotestosterone)
- **Target**: Testis-specific androgen-binding protein (SHBG)
- **Rows**: 17
- **Affinity Data**: 
  - IC50 (nM): 1 value
  - Kd (nM): 16 values
- **Purpose**: Validation data for androgen binding to SHBG

### 2. **1LHU-EST_Validation_Affinities.tsv**
- **PDB ID**: 1LHU
- **Ligand**: EST (Estradiol/17β-Estradiol)
- **Target**: Testis-specific androgen-binding protein (SHBG)
- **Rows**: 10
- **Affinity Data**:
  - IC50 (nM): 2 values
  - Kd (nM): 8 values
- **Purpose**: Validation data for estrogen binding to SHBG

### 3. **1LHV-NOG_Validation_Affinities.tsv**
- **PDB ID**: 1LHV
- **Ligand**: NOG (Unknown ligand code)
- **Target**: Testis-specific androgen-binding protein (SHBG)
- **Rows**: 45
- **Affinity Data**:
  - IC50 (nM): 1 value
  - Kd (nM): 44 values
- **Purpose**: Validation data for ligand binding to SHBG

### 4. **1S9P-DES_Validation_Affinities.tsv**
- **PDB ID**: 1S9P
- **Ligand**: DES (Diethylstilbestrol)
- **Target**: Estrogen-Related Receptor, gamma (ERRγ)
- **Rows**: 7
- **Affinity Data**:
  - IC50 (nM): 6 values
  - EC50 (nM): 1 value
- **Purpose**: Validation data for DES binding to ERRγ

### 5. **1S9Q-OHT_Validation_Affinities.tsv**
- **PDB ID**: 1S9Q
- **Ligand**: OHT (4-Hydroxytamoxifen)
- **Target**: Estrogen-Related Receptor, gamma (ERRγ)
- **Rows**: 51
- **Affinity Data**:
  - IC50 (nM): 47 values
- **Purpose**: Validation data for OHT binding to ERRγ

### 6. **1XOW-R18_Validation_Affinities.tsv**
- **PDB ID**: 1XOW
- **Ligand**: R18 (Unknown ligand code)
- **Target**: Androgen Receptor (AR)
- **Rows**: 28
- **Affinity Data**:
  - Ki (nM): 2 values
  - IC50 (nM): 25 values
  - EC50 (nM): 1 value
- **Purpose**: Validation data for ligand binding to AR

### 7. **1ZUC-T98_Validation_Affinities.tsv**
- **PDB ID**: 1ZUC
- **Ligand**: T98 (Unknown ligand code)
- **Target**: Progesterone receptor (PR)
- **Rows**: 51
- **Affinity Data**:
  - IC50 (nM): 9 values
  - EC50 (nM): 42 values
- **Purpose**: Validation data for ligand binding to PR

### 8. **2J7X-EST_Validation_Affinities.tsv**
- **PDB ID**: 2J7X
- **Ligand**: EST (Estradiol/17β-Estradiol)
- **Target**: Estrogen receptor (ESR)
- **Rows**: 8
- **Affinity Data**:
  - Kd (nM): 1 value
  - EC50 (nM): 7 values
- **Purpose**: Validation data for estrogen binding to ESR

### 9. **2W8Y-486_Validation_Affinities.tsv**
- **PDB ID**: 2W8Y
- **Ligand**: 486 (Unknown ligand code)
- **Target**: Progesterone receptor (PR)
- **Rows**: 151 (Largest file)
- **Affinity Data**:
  - Ki (nM): 17 values
  - IC50 (nM): 125 values
  - EC50 (nM): 9 values
- **Purpose**: Validation data for ligand binding to PR

### 10. **2W8Y-NDR_Validation_Affinities.tsv**
- **PDB ID**: 2W8Y
- **Ligand**: NDR (Unknown ligand code)
- **Target**: Progesterone receptor (PR)
- **Rows**: 45
- **Affinity Data**:
  - Ki (nM): 5 values
  - IC50 (nM): 36 values
  - Kd (nM): 2 values
  - EC50 (nM): 2 values
- **Purpose**: Validation data for ligand binding to PR

### 11. **3B67-B67_Validation_Affinities.tsv**
- **PDB ID**: 3B67
- **Ligand**: B67 (Unknown ligand code)
- **Target**: Androgen receptor (AR)
- **Rows**: 33
- **Affinity Data**:
  - Ki (nM): 29 values
  - IC50 (nM): 2 values
  - EC50 (nM): 4 values
- **Purpose**: Validation data for ligand binding to AR

### 12. **3HQ5-GKK_Validation_Affinities.tsv**
- **PDB ID**: 3HQ5
- **Ligand**: GKK (Unknown ligand code)
- **Target**: Progesterone receptor (PR)
- **Rows**: 70
- **Affinity Data**:
  - IC50 (nM): 25 values
  - EC50 (nM): 45 values
- **Purpose**: Validation data for ligand binding to PR

---

## 🎯 Target Receptors

### 1. **Testis-specific androgen-binding protein (SHBG)**
- **Files**: 3 files (1F5F-DHT, 1LHU-EST, 1LHV-NOG)
- **Total Rows**: 72
- **Purpose**: Sex hormone-binding globulin - binds androgens and estrogens

### 2. **Estrogen-Related Receptor, gamma (ERRγ)**
- **Files**: 2 files (1S9P-DES, 1S9Q-OHT)
- **Total Rows**: 58
- **Purpose**: Nuclear receptor related to estrogen receptors

### 3. **Androgen Receptor (AR)**
- **Files**: 2 files (1XOW-R18, 3B67-B67)
- **Total Rows**: 61
- **Purpose**: Primary testosterone receptor (male hormone receptor)

### 4. **Progesterone Receptor (PR)**
- **Files**: 4 files (1ZUC-T98, 2W8Y-486, 2W8Y-NDR, 3HQ5-GKK)
- **Total Rows**: 317 (Largest dataset)
- **Purpose**: Progesterone hormone receptor

### 5. **Estrogen Receptor (ESR)**
- **Files**: 1 file (2J7X-EST)
- **Total Rows**: 8
- **Purpose**: Estrogen receptor

---

## 📊 Data Structure

### Common Columns (49-61 columns per file)

**Ligand Information:**
- `BindingDB Reactant_set_id`
- `Ligand SMILES` - Chemical structure
- `Ligand InChI` - Chemical identifier
- `Ligand InChI Key`
- `BindingDB MonomerID`
- `BindingDB Ligand Name`
- `Ligand HET ID in PDB` - PDB ligand identifier

**Target Information:**
- `Target Name Assigned by Curator or DataSource`
- `Target Source Organism According to Curator or DataSource`
- `BindingDB Target Chain Sequence` - Protein sequence
- `PDB ID(s) of Target Chain`
- `UniProt (SwissProt) Primary ID of Target Chain`
- `UniProt (SwissProt) Recommended Name of Target Chain`

**Binding Affinity Data:**
- `Ki (nM)` - Inhibition constant
- `IC50 (nM)` - Half-maximal inhibitory concentration
- `Kd (nM)` - Dissociation constant
- `EC50 (nM)` - Half-maximal effective concentration
- `kon (M-1-s-1)` - Association rate constant
- `koff (s-1)` - Dissociation rate constant

**Experimental Conditions:**
- `pH`
- `Temp (C)` - Temperature in Celsius

**Metadata:**
- `Curation/DataSource` - Data source (BindingDB, ChEMBL, etc.)
- `Article DOI`
- `PMID` - PubMed ID
- `Authors`
- `Institution`
- `PubChem CID`, `PubChem SID`
- `ChEMBL ID of Ligand`
- `DrugBank ID of Ligand`
- `PDB ID(s) for Ligand-Target Complex`

---

## 🔬 Affinity Types Explained

### **Ki (nM)** - Inhibition Constant
- Measures how tightly a ligand binds to a receptor
- Lower values = stronger binding
- Used for competitive binding assays

### **IC50 (nM)** - Half-Maximal Inhibitory Concentration
- Concentration needed to inhibit 50% of activity
- Lower values = more potent inhibitor
- Used for functional assays

### **Kd (nM)** - Dissociation Constant
- Measures binding affinity at equilibrium
- Lower values = stronger binding
- Used for direct binding assays

### **EC50 (nM)** - Half-Maximal Effective Concentration
- Concentration needed to achieve 50% of maximum effect
- Lower values = more potent agonist
- Used for functional assays

---

## 🎯 Use Cases

### 1. **Model Validation**
- Compare predicted binding affinities with experimental values
- Validate model performance on real biological data
- Calculate correlation coefficients (Pearson, Spearman)

### 2. **Benchmarking**
- Test model accuracy on known binding affinities
- Compare with other models in literature
- Identify model strengths and weaknesses

### 3. **Training Data**
- Use as additional training data (if not already in training set)
- Augment existing datasets
- Improve model generalization

### 4. **Analysis**
- Analyze binding patterns across different receptors
- Compare affinities for different ligands
- Study structure-activity relationships

---

## 📈 Data Distribution

### By Target:
- **Progesterone Receptor (PR)**: 317 rows (61%)
- **Testis-specific androgen-binding protein (SHBG)**: 72 rows (14%)
- **Estrogen-Related Receptor, gamma (ERRγ)**: 58 rows (11%)
- **Androgen Receptor (AR)**: 61 rows (12%)
- **Estrogen Receptor (ESR)**: 8 rows (2%)

### By Affinity Type:
- **IC50 (nM)**: Most common (appears in 11/12 files)
- **EC50 (nM)**: Common (appears in 8/12 files)
- **Kd (nM)**: Moderate (appears in 5/12 files)
- **Ki (nM)**: Less common (appears in 4/12 files)

---

## 🔗 Connection to Project

### Relevance to ToxiGAN Project:

1. **Hormone Receptors**: These files contain data for hormone receptors (AR, ESR, PR, ERRγ, SHBG) which are directly relevant to our sex-dependent analysis.

2. **Validation Data**: These can be used to validate our model predictions against experimental binding affinities.

3. **Expansion Opportunities**:
   - **AR (Androgen Receptor)**: We already added AR in Phase 2
   - **ESR (Estrogen Receptor)**: We already have ESR1 and ESR2
   - **PR (Progesterone Receptor)**: Could be added for more comprehensive analysis
   - **ERRγ (Estrogen-Related Receptor gamma)**: Could be added for broader coverage

4. **Model Evaluation**: These files provide ground truth data to evaluate our model's predictive performance.

---

## 📝 Next Steps

### Potential Actions:

1. **Load and Parse Data**:
   - Create a script to load all TSV files
   - Extract binding affinity values
   - Normalize units (all in nM)

2. **Compare with Predictions**:
   - Run our model on ligands from these files
   - Compare predicted vs experimental affinities
   - Calculate correlation metrics

3. **Expand Analysis**:
   - Add PR (Progesterone Receptor) to our analysis
   - Include ERRγ if relevant
   - Create comprehensive hormone receptor analysis

4. **Validation Report**:
   - Generate validation metrics
   - Create comparison plots
   - Document model performance

---

## ✅ Summary

**What We Have:**
- 12 validation files with experimental binding affinity data
- 516 total binding affinity measurements
- 6 different hormone receptors
- 4 types of affinity measurements (Ki, IC50, Kd, EC50)
- Complete ligand and target information
- PDB structures and UniProt IDs

**What This Means:**
- **Validation Data**: Ground truth for model evaluation
- **Expansion Opportunities**: Can add more receptors (PR, ERRγ)
- **Benchmarking**: Can compare our predictions with experimental values
- **Analysis**: Can study binding patterns across hormone receptors

**Relevance:**
- Directly relevant to our sex-dependent analysis
- Complements our existing hormone receptor predictions
- Provides experimental validation for our model

---

**These files are valuable validation datasets that can be used to evaluate and improve our model's predictive performance!** 🎉








