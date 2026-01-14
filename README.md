# Drug-Receptor Binding Prediction Pipeline

A comprehensive end-to-end AI pipeline for predicting drug-receptor binding affinities using Graph Neural Networks and protein language models.

## 🎯 Overview

This pipeline combines 3D molecular graphs with protein sequence embeddings to predict binding affinities between small molecules and protein receptors. It's designed for drug discovery, toxicology assessment, and understanding molecular interactions.

### Key Features
- **Hybrid Architecture**: 3D molecular graphs (GNN) + protein embeddings (ESM-2)
- **Scaffold-Based Splits**: Prevents data leakage in evaluation
- **Production Ready**: Modular design with comprehensive logging and QC
- **NSAID Application**: Predicts hormone receptor interactions for common drugs

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- 8GB+ RAM recommended
- GPU optional but recommended for training

### Installation & Execution
```bash
# Clone and navigate to project
cd toxigan

# Run complete pipeline (all 5 stages)
bash run_all_stages.sh
```

The pipeline will automatically:
1. Extract protein features using ESM-2
2. Generate 3D molecular graphs from SMILES
3. Assemble dataset with scaffold splits
4. Train hybrid GNN model
5. Evaluate and generate NSAID predictions

## 📊 Pipeline Stages

| Stage | Purpose | Runtime | Key Outputs |
|-------|---------|---------|-------------|
| **1** | Protein Feature Extraction | 2-60 min | ESM-2 embeddings (320-D) |
| **2** | Ligand Feature Extraction | 5 min-8 hrs | 3D molecular graphs |
| **3** | Dataset Assembly | 1-60 min | Scaffold-split dataset |
| **4** | Model Training | 10 min-12 hrs | Trained GNN model |
| **5** | Evaluation & Inference | 2-45 min | Performance metrics + NSAID predictions |

## 🧠 Model Architecture

```
Input:
├── Ligand: SMILES → 3D Graph → SchNet/DimeNet++ → 128-D vector
└── Protein: Sequence → ESM-2 → MLP → 128-D vector

Fusion: Concatenate → MLP → Binding Affinity (pAff)
```

### Performance Targets
- **Good**: RMSE < 1.5, Pearson R > 0.6
- **Excellent**: RMSE < 1.0, Pearson R > 0.8
- **State-of-art**: RMSE < 0.8, Pearson R > 0.9

## 📁 Project Structure

```
toxigan/
├── src/                    # Source code modules
├── outputs/                # Stage outputs
│   ├── protein_step/       # Protein embeddings & cache
│   ├── ligand_step/        # Molecular graphs & cache
│   ├── dataset_step/       # Assembled dataset
│   ├── model_step/         # Trained models
│   └── eval_step/          # Evaluation results
├── run_step*.sh           # Execution scripts
├── requirements_step*.txt # Dependencies per stage
└── *.tsv                  # BindingDB data files
```

## 📋 Requirements

### Core Dependencies
- **PyTorch** 2.0+ (deep learning)
- **PyTorch Geometric** 2.3+ (graph neural networks)
- **Transformers** 4.21+ (protein language models)
- **RDKit** 2022.9+ (cheminformatics)
- **Scientific Stack**: NumPy, Pandas, Scikit-learn

### Installation
```bash
# Each stage has specific requirements
pip install -r requirements_step1.txt  # Protein processing
pip install -r requirements_step2.txt  # Molecular graphs
pip install -r requirements_step3.txt  # Dataset assembly
pip install -r requirements_step4.txt  # Model training
pip install -r requirements_step5.txt  # Evaluation
```

## 🔬 NSAID Application

The pipeline includes a specialized application for predicting NSAID drug interactions with hormone receptors:

### Target Drugs
- Ibuprofen, Naproxen, Aspirin, Celecoxib
- Diclofenac, Indomethacin, Meloxicam, Piroxicam

### Target Receptors
- **ESR1**: Estrogen Receptor Alpha
- **ESR2**: Estrogen Receptor Beta

### Clinical Relevance
- **Endocrine disruption**: Assess hormone signaling effects
- **Side effect prediction**: Identify potential adverse reactions
- **Mechanistic insights**: Understand molecular interaction basis

## 📈 Key Outputs

### Model Performance
- **Training curves**: Loss and metric progression
- **Prediction plots**: Actual vs predicted scatter plots
- **Residual analysis**: Error distribution assessment
- **Correlation metrics**: Pearson and Spearman coefficients

### NSAID Predictions
- **Binding affinities**: Predicted pAff values for drug-receptor pairs
- **Heatmap visualization**: Comparative binding strength matrix
- **Clinical interpretation**: Strong/Moderate/Weak binding categories

## 🛠️ Advanced Usage

### Individual Stage Execution
```bash
# Run stages independently
bash run_step1.sh  # Protein features
bash run_step2.sh  # Ligand features
bash run_step3.sh  # Dataset assembly
bash run_step4.sh  # Model training
bash run_step5.sh  # Evaluation
```

### Customization Options
```bash
# Example: Custom model training
python src/run_step4.py \
    --gnn-type dimenet \
    --batch-size 64 \
    --learning-rate 5e-4 \
    --max-epochs 200
```

### Configuration
Edit `src/config.py` for global settings:
- Model parameters (embedding dimensions, architectures)
- Processing limits (sequence length, molecule size)
- Training hyperparameters (batch size, learning rate)
- Split ratios and random seeds

## 📊 Quality Control

### Data Validation
- **Protein sequences**: Length and amino acid validation
- **SMILES strings**: Chemical validity and 3D conformer generation
- **Binding affinities**: Unit conversion and outlier detection
- **Scaffold splits**: Leakage prevention and balance assessment

### Model Validation
- **Training monitoring**: Real-time loss and metric tracking
- **Overfitting detection**: Train/validation performance comparison
- **Generalization testing**: Held-out scaffold evaluation
- **Statistical significance**: Correlation p-values and confidence intervals

## 🔧 Troubleshooting

### Common Issues
- **Memory errors**: Reduce batch size or use CPU
- **RDKit installation**: Use conda for easier setup
- **GPU not detected**: Check CUDA installation and PyTorch version
- **Slow training**: Verify GPU utilization and consider smaller models

### Performance Optimization
- **Hardware**: Use GPU for training, multiple CPU cores for preprocessing
- **Batch size**: Increase for better GPU utilization (if memory allows)
- **Caching**: Leverage cached features for repeated runs
- **Parallel processing**: Enable multiprocessing for molecular graph generation

## 📚 Documentation

- **Stage READMEs**: Detailed documentation in each `outputs/*/README.md`
- **Implementation Summary**: Comprehensive overview in `IMPLEMENTATION_SUMMARY.md`
- **Code Documentation**: Inline docstrings and type hints throughout

## 🤝 Contributing

This pipeline is designed for research and educational use. Key areas for extension:
- **New architectures**: Additional GNN models or fusion strategies
- **Data sources**: Integration with other binding databases
- **Applications**: Extension to new drug classes or target families
- **Optimization**: Performance improvements and scalability enhancements

## 📄 License

This project is provided for research and educational purposes. Please cite appropriately if used in publications.

## 🙏 Acknowledgments

- **ESM-2**: Meta AI's evolutionary scale modeling
- **PyTorch Geometric**: Graph neural network framework
- **RDKit**: Open-source cheminformatics toolkit
- **BindingDB**: Comprehensive binding affinity database

---

For detailed implementation information, see `IMPLEMENTATION_SUMMARY.md`.