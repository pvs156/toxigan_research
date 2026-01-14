#!/usr/bin/env python3
"""
Test the augmented model on the test dataset (9 drugs × 6 receptors).

This script:
1. Loads the trained augmented model
2. Loads the test dataset (9 drugs × 6 receptors = 54 samples)
3. Generates features for test samples
4. Makes predictions
5. Saves results
"""

import sys
from pathlib import Path
import argparse
from typing import Dict, Optional

import pandas as pd
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
import pickle
from tqdm import tqdm

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from src.training.model_multiview import HormoNetMultiView
    from src.io.file_paths import PROCESSED, MODELS, REPORTS, ensure_dirs
    from src.combine_training_data import aac, AA
except ImportError:
    # Define paths directly
    ROOT = Path(__file__).resolve().parents[1]
    PROCESSED = ROOT / "data" / "processed"
    MODELS = ROOT / "models"
    REPORTS = ROOT / "reports"
    
    def ensure_dirs():
        PROCESSED.mkdir(parents=True, exist_ok=True)
        MODELS.mkdir(parents=True, exist_ok=True)
        REPORTS.mkdir(parents=True, exist_ok=True)
    
    # Import model
    sys.path.insert(0, str(Path(__file__).parent))
    from training.model_multiview import HormoNetMultiView
    
    # Define AAC function
    AA = list("ACDEFGHIKLMNPQRSTVWY")
    def aac(seq: str) -> np.ndarray:
        """Calculate Amino Acid Composition."""
        counts = np.array([seq.count(aa) for aa in AA], dtype=float)
        total = counts.sum()
        if total == 0:
            return np.zeros(len(AA), dtype=float)
        return counts / total

# Paths
TEST_DATASET = Path("outputs/test_dataset_9drugs_6receptors/test_samples.csv")
MODEL_PATH = MODELS / "hormonet_augmented.pt"
SCALER_PATH = MODELS / "scaler_augmented.pkl"
OUTPUT_DIR = Path("outputs/test_predictions")
RESULTS_CSV = OUTPUT_DIR / "test_predictions.csv"
RESULTS_PARQUET = OUTPUT_DIR / "test_predictions.parquet"

def extract_protein_features_from_sequence(seq: str) -> Dict:
    """Extract AAC and PseAAC features from protein sequence."""
    # AAC features
    aac_vec = aac(seq)
    aac_features = {f"aac_{aa}": aac_vec[i] for i, aa in enumerate(AA)}
    
    # PseAAC stub (30 zeros - same as existing pipeline)
    pseaac_features = {f"pseaac_{i}": 0.0 for i in range(30)}
    
    return {
        **aac_features,
        **pseaac_features,
        "length": len(seq)
    }

def load_protein_embedding(embedding_path: Path) -> Optional[np.ndarray]:
    """Load protein embedding from npz file."""
    try:
        data = np.load(embedding_path)
        if 'embedding' in data:
            return data['embedding']
        elif len(data.files) == 1:
            return data[data.files[0]]
        return None
    except Exception as e:
        print(f"  Error loading {embedding_path}: {e}")
        return None

def load_ligand_graph(graph_path: Path) -> Optional[Dict]:
    """Load ligand graph from pt file."""
    try:
        data = torch.load(graph_path, map_location='cpu')
        if isinstance(data, dict):
            return data.get('data', data)
        return data
    except Exception as e:
        print(f"  Error loading {graph_path}: {e}")
        return None

def generate_features_for_test_samples(test_samples_df: pd.DataFrame):
    """Generate features for test samples."""
    print("\n" + "=" * 80)
    print("GENERATING FEATURES FOR TEST SAMPLES")
    print("=" * 80)
    
    # Load protein and ligand manifests
    test_dir = Path("outputs/test_dataset_9drugs_6receptors")
    
    protein_manifest_path = test_dir / "protein_manifest.parquet"
    ligand_manifest_path = test_dir / "ligand_manifest.parquet"
    
    print(f"\nLoading manifests...")
    protein_manifest = pd.read_parquet(protein_manifest_path)
    ligand_manifest = pd.read_parquet(ligand_manifest_path)
    
    print(f"  Protein embeddings: {len(protein_manifest)}")
    print(f"  Ligand graphs: {len(ligand_manifest)}")
    
    # Load drug embeddings if available
    drug_embeddings_path = MODELS / "drug_embeddings.parquet"
    drug_embeds = None
    if drug_embeddings_path.exists():
        drug_embeds = pd.read_parquet(drug_embeddings_path)
        print(f"  Drug embeddings: {len(drug_embeds)}")
    
    # Create mappings
    seq_hash_to_embedding_path = {}
    if 'embedding_path' in protein_manifest.columns:
        seq_hash_to_embedding_path = dict(zip(protein_manifest['seq_hash'], protein_manifest['embedding_path']))
    elif 'seq_hash' in protein_manifest.columns:
        # Try to construct path from seq_hash
        for seq_hash in protein_manifest['seq_hash']:
            embedding_path = Path("outputs/protein_step/cache/prot") / f"{seq_hash}.npz"
            if embedding_path.exists():
                seq_hash_to_embedding_path[seq_hash] = str(embedding_path)
    
    smiles_hash_to_graph_path = {}
    if 'graph_path' in ligand_manifest.columns:
        smiles_hash_to_graph_path = dict(zip(ligand_manifest['smiles_hash'], ligand_manifest['graph_path']))
    elif 'smiles_hash' in ligand_manifest.columns:
        # Try to construct path from smiles_hash
        for smiles_hash in ligand_manifest['smiles_hash']:
            graph_path = Path("outputs/ligand_step/cache/lig") / f"{smiles_hash}.pt"
            if graph_path.exists():
                smiles_hash_to_graph_path[smiles_hash] = str(graph_path)
    
    # Get receptor sequences from protein manifest or embedding files
    seq_hash_to_seq = {}
    if 'sequence' in protein_manifest.columns:
        seq_hash_to_seq = dict(zip(protein_manifest['seq_hash'], protein_manifest['sequence']))
    else:
        # Try to load from embedding files
        for seq_hash, embedding_path in seq_hash_to_embedding_path.items():
            try:
                data = np.load(embedding_path)
                if 'sequence' in data:
                    seq_hash_to_seq[seq_hash] = str(data['sequence'])
            except:
                pass
    
    # Generate features
    print("\nGenerating features for test samples...")
    features_list = []
    
    for idx, row in tqdm(test_samples_df.iterrows(), total=len(test_samples_df), desc="Processing samples"):
        seq_hash = row['seq_hash']
        smiles_hash = row['smiles_hash']
        drug_name = row['drug_name']
        receptor_name = row['receptor_name']
        
        # Get protein sequence
        seq = None
        if seq_hash in seq_hash_to_seq:
            seq = seq_hash_to_seq[seq_hash]
        else:
            # Try to load from embedding file
            embedding_path = seq_hash_to_embedding_path.get(seq_hash)
            if embedding_path and Path(embedding_path).exists():
                try:
                    data = np.load(embedding_path)
                    if 'sequence' in data:
                        seq = str(data['sequence'])
                except:
                    pass
            
            if seq is None:
                print(f"  Warning: No sequence found for {receptor_name} (seq_hash: {seq_hash})")
                continue
        
        # Extract protein features (AAC + PseAAC)
        protein_features = extract_protein_features_from_sequence(seq)
        
        # Create receptor and target features (same for test dataset)
        rec_features = {f"rec_{k}": v for k, v in protein_features.items()}
        tar_features = {f"tar_{k}": v for k, v in protein_features.items()}
        
        # Get drug embeddings if available
        # Note: We'll only use drug embeddings if they were used in training
        drug_features = {}
        # For now, skip drug embeddings to match training data (102 features)
        # If training data includes drug embeddings, we'll add them here
        
        # Combine features
        combined_features = {
            **rec_features,
            **tar_features,
            **drug_features
        }
        
        features_list.append({
            'drug_name': drug_name,
            'receptor_name': receptor_name,
            'seq_hash': seq_hash,
            'smiles_hash': smiles_hash,
            **combined_features
        })
    
    features_df = pd.DataFrame(features_list)
    print(f"\nGenerated features for {len(features_df)} samples")
    print(f"  Feature columns: {len([c for c in features_df.columns if c.startswith(('rec_', 'tar_', 'drug_'))])}")
    
    return features_df

def make_predictions(features_df: pd.DataFrame, model_path: Path, scaler_path: Path, device=None):
    """Make predictions using the trained model."""
    print("\n" + "=" * 80)
    print("MAKING PREDICTIONS")
    print("=" * 80)
    
    if device is None:
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"\nUsing device: {device}")
    
    # Load scaler
    print("\nLoading scaler...")
    with open(scaler_path, 'rb') as f:
        scaler = pickle.load(f)
    
    # Extract features (exclude metadata columns)
    feature_cols = [c for c in features_df.columns if c.startswith(('rec_', 'tar_', 'drug_'))]
    # Make sure we only have numeric columns
    feature_cols = [c for c in feature_cols if c not in ['drug_name', 'receptor_name', 'seq_hash', 'smiles_hash']]
    X = features_df[feature_cols].values.astype(np.float32)
    
    print(f"  Feature matrix: {X.shape}")
    
    # Standardize
    X_scaled = scaler.transform(X)
    
    # Load model
    print("\nLoading model...")
    input_dim = X_scaled.shape[1]
    
    # Check if model was trained with BCEWithLogitsLoss (no sigmoid in final layer)
    # We'll create model without sigmoid first, then check the state dict
    model = HormoNetMultiView(input_dim=input_dim, hidden_dims=[256, 128, 64]).to(device)
    
    # Remove sigmoid from model (we'll apply it manually if needed)
    model.network = nn.Sequential(*list(model.network.children())[:-1])
    
    # Load weights
    state_dict = torch.load(model_path, map_location=device)
    model.load_state_dict(state_dict, strict=False)
    model.eval()
    
    print(f"  Model parameters: {model.get_num_params():,}")
    
    # Make predictions
    print("\nMaking predictions...")
    X_tensor = torch.FloatTensor(X_scaled).to(device)
    
    with torch.no_grad():
        outputs = model(X_tensor)
        if outputs.dim() > 1:
            outputs = outputs.squeeze()
        
        # Model was trained with BCEWithLogitsLoss, so outputs are logits
        # Apply sigmoid to get probabilities
        probs = torch.sigmoid(outputs).cpu().numpy()
        
        # Debug: print raw outputs
        print(f"  Raw outputs range: {outputs.min().item():.4f} - {outputs.max().item():.4f}")
        print(f"  Raw outputs mean: {outputs.mean().item():.4f}")
    
    # Create results dataframe
    results_df = features_df[['drug_name', 'receptor_name', 'seq_hash', 'smiles_hash']].copy()
    results_df['binding_probability'] = probs
    results_df['predicted_label'] = (probs > 0.5).astype(int)
    
    print(f"\nPredictions complete:")
    print(f"  Total samples: {len(results_df)}")
    print(f"  Positive predictions: {results_df['predicted_label'].sum()} ({results_df['predicted_label'].mean()*100:.1f}%)")
    print(f"  Negative predictions: {(results_df['predicted_label']==0).sum()} ({(1-results_df['predicted_label'].mean())*100:.1f}%)")
    print(f"  Probability range: {probs.min():.4f} - {probs.max():.4f}")
    print(f"  Probability mean: {probs.mean():.4f} ± {probs.std():.4f}")
    
    return results_df, probs

def main():
    parser = argparse.ArgumentParser(description="Test augmented model on test dataset")
    parser.add_argument("--test_dataset", type=Path, default=TEST_DATASET,
                        help="Path to test dataset CSV")
    parser.add_argument("--model", type=Path, default=MODEL_PATH,
                        help="Path to trained model")
    parser.add_argument("--scaler", type=Path, default=SCALER_PATH,
                        help="Path to scaler")
    parser.add_argument("--output_dir", type=Path, default=OUTPUT_DIR,
                        help="Output directory for predictions")
    
    args = parser.parse_args()
    
    ensure_dirs()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 80)
    print("TESTING AUGMENTED MODEL ON TEST DATASET")
    print("=" * 80)
    
    # Load test dataset
    print(f"\nLoading test dataset from {args.test_dataset}...")
    test_samples_df = pd.read_csv(args.test_dataset)
    print(f"  Test samples: {len(test_samples_df)}")
    print(f"  Drugs: {test_samples_df['drug_name'].nunique()}")
    print(f"  Receptors: {test_samples_df['receptor_name'].nunique()}")
    
    # Generate features
    features_df = generate_features_for_test_samples(test_samples_df)
    
    # Make predictions
    results_df, probs = make_predictions(features_df, args.model, args.scaler)
    
    # Save results
    print("\n" + "=" * 80)
    print("SAVING RESULTS")
    print("=" * 80)
    
    results_df.to_csv(args.output_dir / "test_predictions.csv", index=False)
    results_df.to_parquet(args.output_dir / "test_predictions.parquet", index=False)
    
    # Create summary
    summary = {
        'total_samples': len(results_df),
        'drugs': sorted(results_df['drug_name'].unique()),
        'receptors': sorted(results_df['receptor_name'].unique()),
        'positive_predictions': int(results_df['predicted_label'].sum()),
        'negative_predictions': int((results_df['predicted_label']==0).sum()),
        'probability_stats': {
            'min': float(probs.min()),
            'max': float(probs.max()),
            'mean': float(probs.mean()),
            'std': float(probs.std())
        }
    }
    
    import json
    with open(args.output_dir / "summary.json", 'w') as f:
        json.dump(summary, f, indent=2)
    
    print(f"\nResults saved to:")
    print(f"  CSV: {args.output_dir / 'test_predictions.csv'}")
    print(f"  Parquet: {args.output_dir / 'test_predictions.parquet'}")
    print(f"  Summary: {args.output_dir / 'summary.json'}")
    
    print("\n" + "=" * 80)
    print("TESTING COMPLETE")
    print("=" * 80)
    print(f"\nSummary:")
    print(f"  Total predictions: {summary['total_samples']}")
    print(f"  Positive: {summary['positive_predictions']} ({summary['positive_predictions']/summary['total_samples']*100:.1f}%)")
    print(f"  Negative: {summary['negative_predictions']} ({summary['negative_predictions']/summary['total_samples']*100:.1f}%)")
    print(f"  Probability range: {summary['probability_stats']['min']:.4f} - {summary['probability_stats']['max']:.4f}")

if __name__ == "__main__":
    main()

