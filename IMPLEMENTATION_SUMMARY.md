# Drug-Receptor Binding Prediction Pipeline
## Implementation Summary

This document provides a comprehensive overview of the end-to-end AI pipeline for predicting drug-receptor binding affinities using Graph Neural Networks.

---

## 🎯 Project Overview

**Goal**: Build a research-grade pipeline that predicts ligand-protein binding affinity using molecular graphs and protein embeddings.

**Architecture**: Hybrid model combining 3D molecular graphs (GNN) with protein sequence embeddings (ESM-2) for binding affinity prediction.

**Data**: BindingDB format TSV files with SMILES strings, protein sequences, and experimental binding affinities.

---

## 📁 Project Structure

```
toxigan/
├── src/                          # Source code modules
│   ├── config.py                 # Global configuration
│   ├── utils_common.py           # Common utilities
│   ├── model_architectures.py    # Neural network models
│   ├── run_step1.py              # Stage 1: Protein features
│   ├── run_step2.py              # Stage 2: Ligand features
│   ├── run_step3.py              # Stage 3: Dataset assembly
│   ├── run_step4.py              # Stage 4: Model training
│   └── run_step5.py              # Stage 5: Evaluation
├── outputs/                      # Stage outputs
│   ├── protein_step/             # Protein embeddings
│   ├── ligand_step/              # Molecular graphs
│   ├── dataset_step/             # Assembled dataset
│   ├── model_step/               # Trained models
│   └── eval_step/                # Evaluation results
├── run_step1.sh                  # Stage 1 execution script
├── run_step2.sh                  # Stage 2 execution script
├── run_step3.sh                  # Stage 3 execution script
├── run_step4.sh                  # Stage 4 execution script
├── run_step5.sh                  # Stage 5 execution script
├── run_all_stages.sh             # Master execution script
├── requirements_step1.txt        # Stage 1 dependencies
├── requirements_step2.txt        # Stage 2 dependencies
├── requirements_step3.txt        # Stage 3 dependencies
├── requirements_step4.txt        # Stage 4 dependencies
├── requirements_step5.txt        # Stage 5 dependencies
└── *.tsv                         # BindingDB data files (7 files)
```

---

## 🔄 Pipeline Stages

### Stage 1: Protein Feature Extraction
**Purpose**: Extract amino acid sequence embeddings using Facebook ESM-2 model.

**Key Features**:
- Robust TSV parsing with multiple encoding support
- SHA-1 sequence deduplication across files
- Quality control (length, amino acid validation)
- Non-standard residue masking with 'X'
- Mean-pooled 320-D ESM-2 embeddings
- Deterministic caching by sequence hash

**Outputs**:
- `protein_manifest.parquet`: Unique sequences with metadata
- `pair_index.parquet`: TSV row to sequence hash mapping
- `cache/prot/*.npz`: Cached embeddings

**Runtime**: 2-60 minutes depending on dataset size

### Stage 2: Ligand Feature Extraction
**Purpose**: Convert SMILES strings to 3D molecular graphs.

**Key Features**:
- SMILES canonicalization and sanitization
- 3D conformer generation (ETKDGv3 → MMFF94 → UFF)
- Salt removal and charge neutralization
- PyTorch Geometric graph conversion
- Parallel processing with multiprocessing
- Deterministic caching by SMILES hash

**Outputs**:
- `ligand_manifest.parquet`: Unique molecules with metadata
- `pair_index_lig.parquet`: TSV row to SMILES hash mapping
- `cache/lig/*.pt`: Cached 3D graphs

**Runtime**: 5 minutes - 8 hours depending on molecular complexity

### Stage 3: Dataset Assembly
**Purpose**: Merge protein and ligand features with binding affinity labels.

**Key Features**:
- Affinity extraction from Ki/Kd/IC50/EC50 columns
- Conversion to pAff = -log10(M) scale
- Data deduplication with measurement averaging
- Bemis-Murcko scaffold-based train/val/test splits (80/10/10)
- Scaffold leakage validation
- PyTorch dataset class creation

**Outputs**:
- `samples.parquet`: Merged protein-ligand-affinity dataset
- `split_assignments.parquet`: Scaffold-based split assignments
- `index_{train/val/test}.parquet`: Split indices

**Runtime**: 1-60 minutes depending on dataset size

### Stage 4: Model Training
**Purpose**: Train hybrid GNN model for binding affinity prediction.

**Architecture**:
```
Ligand: [3D Graph] → GNN(SchNet/DimeNet++) → [128-D]
Protein: [320-D ESM-2] → MLP(256→128) → [128-D]
Fusion: [256-D concat] → MLP(256→128→1) → [pAff]
```

**Key Features**:
- SchNet or DimeNet++ molecular encoders
- Protein MLP with dropout regularization
- MSE loss with optional Huber/MAE alternatives
- Adam optimizer with learning rate scheduling
- Early stopping with patience-based monitoring
- Comprehensive metric tracking (RMSE, MAE, correlations)

**Outputs**:
- `best_model.pt`: Best validation checkpoint
- `final_model.pt`: Final model state
- `training_curves.png`: Loss and metric plots
- `training_history.json`: Complete training log

**Runtime**: 10 minutes - 12 hours depending on dataset and hardware

### Stage 5: Evaluation & Inference
**Purpose**: Evaluate model performance and generate NSAID predictions.

**Key Features**:
- Comprehensive evaluation on train/val/test splits
- Prediction vs actual scatter plots
- Residual analysis for bias detection
- NSAID drug-receptor binding predictions
- Interactive heatmap visualizations
- Performance benchmarking against literature

**Outputs**:
- `evaluation_results.json`: Complete evaluation metrics
- `{split}_predictions.csv`: Detailed predictions per split
- `nsaid_predictions.csv`: NSAID-receptor binding table
- `nsaid_heatmap.png`: Binding prediction heatmap

**Runtime**: 2-45 minutes depending on dataset size

---

## 🧠 Model Architecture Details

### Hybrid Design Philosophy
The model combines complementary representations:
- **3D molecular graphs** capture geometric and chemical features
- **Protein embeddings** encode evolutionary and structural information
- **Fusion layer** learns interaction patterns between drugs and receptors

### GNN Options

#### SchNet (Default)
- Continuous-filter convolutional networks
- Excellent for 3D molecular property prediction
- Computationally efficient
- Proven performance on binding affinity tasks

#### DimeNet++
- Directional message passing with angular information
- More sophisticated 3D geometry handling
- Higher computational cost
- Better for complex molecular interactions

### Training Strategy
- **Scaffold splits** prevent data leakage from chemical similarity
- **Early stopping** prevents overfitting on small datasets
- **Learning rate scheduling** improves convergence
- **Multiple metrics** provide comprehensive evaluation

---

## 📊 Expected Performance

### Benchmark Targets
- **Good model**: RMSE < 1.5, Pearson R > 0.6
- **Excellent model**: RMSE < 1.0, Pearson R > 0.8
- **State-of-art**: RMSE < 0.8, Pearson R > 0.9

### Typical Results
Based on BindingDB benchmarks:
- **Training RMSE**: 0.8-1.2
- **Test RMSE**: 1.0-1.5
- **Pearson correlation**: 0.6-0.8
- **Spearman correlation**: 0.6-0.8

---

## 🚀 Usage Instructions

### Quick Start
```bash
# Run complete pipeline
bash run_all_stages.sh
```

### Individual Stages
```bash
# Stage 1: Protein features
bash run_step1.sh

# Stage 2: Ligand features  
bash run_step2.sh

# Stage 3: Dataset assembly
bash run_step3.sh

# Stage 4: Model training
bash run_step4.sh

# Stage 5: Evaluation
bash run_step5.sh
```

### Requirements Installation
Each stage has its own requirements file:
```bash
pip install -r requirements_step1.txt  # ESM-2, transformers
pip install -r requirements_step2.txt  # RDKit, PyTorch Geometric
pip install -r requirements_step3.txt  # Scaffold computation
pip install -r requirements_step4.txt  # Training utilities
pip install -r requirements_step5.txt  # Evaluation and visualization
```

---

## 🔧 Configuration Options

### Global Settings (`src/config.py`)
- **Model parameters**: ESM-2 model, embedding dimensions
- **Processing limits**: Max protein length, max atoms per molecule
- **Training parameters**: Batch size, learning rate, epochs
- **Split ratios**: Train/val/test proportions
- **Random seeds**: Reproducibility control

### Command Line Options
Each stage accepts customization parameters:
- **Directories**: Input/output paths
- **Model choices**: GNN architecture selection
- **Hyperparameters**: Batch size, learning rate, etc.
- **Hardware**: CPU/GPU device selection

---

## 📈 Quality Control

### Data Validation
- **Protein sequences**: Length, amino acid composition
- **SMILES strings**: Parsability, 3D conformer generation
- **Binding affinities**: Value extraction, unit conversion
- **Scaffold splits**: Leakage detection, balance validation

### Model Validation
- **Training monitoring**: Loss curves, metric tracking
- **Overfitting detection**: Train/val performance gaps
- **Prediction quality**: Residual analysis, correlation assessment
- **Generalization**: Test set evaluation on held-out scaffolds

---

## 🎯 NSAID Prediction Application

### Target Drugs
- Ibuprofen, Naproxen, Aspirin, Celecoxib
- Diclofenac, Indomethacin, Meloxicam, Piroxicam

### Target Receptors
- **ESR1**: Estrogen Receptor Alpha
- **ESR2**: Estrogen Receptor Beta

### Clinical Relevance
- **Hormone disruption**: NSAIDs may affect estrogen signaling
- **Side effect prediction**: Identify potential endocrine effects
- **Drug repurposing**: Discover novel therapeutic applications

---

## 🔬 Research Applications

### Drug Discovery
- **Virtual screening**: Rank compound libraries by predicted affinity
- **Lead optimization**: Guide chemical modifications
- **Target identification**: Predict off-target interactions

### Toxicology
- **Safety assessment**: Identify potential adverse interactions
- **Mechanism elucidation**: Understand molecular basis of toxicity
- **Risk prioritization**: Focus experimental testing

### Personalized Medicine
- **Biomarker discovery**: Identify predictive protein features
- **Treatment selection**: Match drugs to patient profiles
- **Dosing optimization**: Predict individual response variability

---

## 🛠️ Technical Requirements

### Hardware
- **Minimum**: 8GB RAM, 4 CPU cores
- **Recommended**: 16GB RAM, 8 CPU cores, GPU
- **Optimal**: 32GB RAM, 16 CPU cores, modern GPU

### Software Dependencies
- **Python**: 3.8+
- **PyTorch**: 2.0+
- **PyTorch Geometric**: 2.3+
- **RDKit**: 2022.9+
- **Transformers**: 4.21+
- **Scientific stack**: NumPy, Pandas, Scikit-learn

### Storage Requirements
- **Input data**: 10-100 MB (TSV files)
- **Cached features**: 100 MB - 10 GB
- **Model checkpoints**: 10-100 MB
- **Results**: 10-100 MB

---

## 📚 References & Acknowledgments

### Key Methods
- **ESM-2**: Evolutionary Scale Modeling for protein embeddings
- **SchNet**: Continuous-filter convolutional networks for molecules
- **DimeNet++**: Directional message passing for 3D molecular graphs
- **Scaffold splitting**: Bemis-Murcko scaffolds for realistic evaluation

### Data Sources
- **BindingDB**: Comprehensive binding affinity database
- **PDB**: Protein structure validation
- **ChEMBL**: Chemical bioactivity data

### Software Frameworks
- **PyTorch**: Deep learning framework
- **PyTorch Geometric**: Graph neural network library
- **RDKit**: Cheminformatics toolkit
- **Transformers**: Pre-trained protein language models

---

This implementation provides a complete, production-ready pipeline for drug-receptor binding prediction with state-of-the-art deep learning methods and rigorous validation procedures.












