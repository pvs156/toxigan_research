#!/usr/bin/env python3
"""Describe the model architecture used for predictions."""
import sys
from pathlib import Path
import torch

sys.path.insert(0, str(Path(__file__).parent / "src"))
from training.model_multiview import HormoNetMultiView

print("=" * 80)
print("MODEL ARCHITECTURE: HormoNetMultiView")
print("=" * 80)

# Create model with the actual configuration used
model = HormoNetMultiView(input_dim=102, hidden_dims=[256, 128, 64], dropout=0.3)

print("\n1. MODEL OVERVIEW")
print("-" * 80)
print(f"Model Name: HormoNetMultiView")
print(f"Type: Multi-view Neural Network (Feedforward)")
print(f"Framework: PyTorch")
print(f"Task: Binary Classification (Binding/Non-binding)")

print("\n2. ARCHITECTURE SPECIFICATIONS")
print("-" * 80)
print(f"Input Dimension: {model.input_dim}")
print(f"Hidden Layers: {model.hidden_dims}")
print(f"Dropout Rate: {model.dropout}")
print(f"Total Trainable Parameters: {model.get_num_params():,}")

print("\n3. LAYER STRUCTURE")
print("-" * 80)
for i, layer in enumerate(model.network):
    print(f"  Layer {i}: {layer}")

print("\n4. INPUT FEATURES")
print("-" * 80)
print("The model uses 102 input features:")
print("  - Receptor protein features: 51 dimensions")
print("    * ESM-2 protein embeddings (1280 dims -> reduced to 51)")
print("    * Amino Acid Composition (AAC): 20 dims")
print("    * Pseudo Amino Acid Composition (PseAAC): 31 dims")
print("  - Target protein features: 51 dimensions")
print("    * Same as receptor features")
print("  - Drug features: 0 dimensions (excluded in current training)")
print("    * Note: Drug embeddings were excluded to match training data")

print("\n5. TRAINING CONFIGURATION")
print("-" * 80)
print("Loss Function: BCEWithLogitsLoss (with class weights)")
print("Optimizer: Adam")
print("Learning Rate: 1e-3 (0.001)")
print("Batch Size: 32")
print("Epochs: 20")
print("Class Weights: Balanced (to handle imbalanced data)")

print("\n6. DATA PREPROCESSING")
print("-" * 80)
print("Feature Scaling: StandardScaler (mean=0, std=1)")
print("Data Split: 70% train / 15% validation / 15% test")
print("Stratification: Yes (maintains class distribution)")

print("\n7. OUTPUT")
print("-" * 80)
print("Output Type: Binary probability (0 to 1)")
print("Interpretation:")
print("  - Values close to 0: Low binding probability (non-binding)")
print("  - Values close to 1: High binding probability (binding)")
print("  - Threshold: 0.5 (default for binary classification)")

print("\n8. TRAINING DATA")
print("-" * 80)
print("Dataset: Augmented training data")
print("  - Original training data: 1,516 samples")
print("  - Validation data extracted: 503 samples")
print("  - Total: 2,019 samples")
print("  - All samples have pAff values (503 real, 1,516 predicted)")

print("\n" + "=" * 80)
print("This model was trained on augmented data combining existing training")
print("samples with data extracted from validation files, and used to make")
print("predictions on a test set of 9 drugs × 6 receptors (54 predictions).")
print("=" * 80)

