#!/usr/bin/env python3
"""
Combine validation training data with existing training data.

This script:
1. Loads existing training data (pair_features.parquet)
2. Loads validation training data (from outputs/validation_training/)
3. Converts validation data to same feature format (AAC + PseAAC)
4. Combines both datasets
5. Creates labels (binary from pAff or continuous pAff)
6. Saves combined dataset for training
"""

import sys
import argparse
from pathlib import Path
from typing import Dict, List, Tuple, Optional

import pandas as pd
import numpy as np
from tqdm import tqdm

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Define AAC function locally to avoid import issues
AA = list("ACDEFGHIKLMNPQRSTVWY")

def aac(seq: str) -> np.ndarray:
    """Calculate Amino Acid Composition."""
    counts = np.array([seq.count(aa) for aa in AA], dtype=float)
    total = counts.sum()
    if total == 0:
        return np.zeros(len(AA), dtype=float)
    return counts / total

# Import file paths
try:
    from src.io.file_paths import (
        PAIR_FEATS, INTERIM, PROCESSED, ensure_dirs,
        PAIR_FEATS_WITH_DRUGS
    )
except ImportError:
    # Define paths directly
    ROOT = Path(__file__).resolve().parents[1]
    INTERIM = ROOT / "data" / "interim"
    PROCESSED = ROOT / "data" / "processed"
    PAIR_FEATS = INTERIM / "pair_features.parquet"
    PAIR_FEATS_WITH_DRUGS = INTERIM / "pair_features_with_drugs.parquet"
    
    def ensure_dirs():
        INTERIM.mkdir(parents=True, exist_ok=True)
        PROCESSED.mkdir(parents=True, exist_ok=True)

# Output paths
AUGMENTED_PAIR_FEATS = INTERIM / "pair_features_augmented.parquet"
AUGMENTED_PAIR_FEATS_WITH_LABELS = INTERIM / "pair_features_augmented_with_labels.parquet"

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

def convert_validation_data_to_features(
    validation_dir: Path,
    drug_embeddings_path: Optional[Path] = None
) -> pd.DataFrame:
    """Convert validation training data to feature format."""
    print("\n" + "=" * 80)
    print("CONVERTING VALIDATION DATA TO FEATURE FORMAT")
    print("=" * 80)
    
    # Load validation data
    samples_path = validation_dir / "samples.parquet"
    protein_manifest_path = validation_dir / "protein_manifest.parquet"
    ligand_manifest_path = validation_dir / "ligand_manifest.parquet"
    
    if not samples_path.exists():
        raise FileNotFoundError(f"Validation samples not found: {samples_path}")
    
    print(f"\nLoading validation data from {validation_dir}...")
    samples_df = pd.read_parquet(samples_path)
    protein_manifest = pd.read_parquet(protein_manifest_path)
    ligand_manifest = pd.read_parquet(ligand_manifest_path)
    
    print(f"  Samples: {len(samples_df)}")
    print(f"  Proteins: {len(protein_manifest)}")
    print(f"  Ligands: {len(ligand_manifest)}")
    
    # Load drug embeddings if available
    drug_embeds = None
    if drug_embeddings_path and drug_embeddings_path.exists():
        drug_embeds = pd.read_parquet(drug_embeddings_path)
        print(f"  Drug embeddings: {drug_embeds.shape}")
    
    # Create mapping from seq_hash to sequence
    seq_hash_to_seq = dict(zip(protein_manifest['seq_hash'], protein_manifest['sequence']))
    
    # Create mapping from smiles_hash to drug name (if available)
    smiles_hash_to_drug = {}
    if 'ligand_name' in samples_df.columns:
        # Try to map SMILES to drug names
        for idx, row in samples_df.iterrows():
            smiles_hash = row['smiles_hash']
            ligand_name = row.get('ligand_name', 'Unknown')
            # Map common ligand names to drug names
            drug_name = map_ligand_to_drug(ligand_name)
            smiles_hash_to_drug[smiles_hash] = drug_name
    
    # Convert to feature format
    print("\nConverting to feature format...")
    rows = []
    
    for idx, row in tqdm(samples_df.iterrows(), total=len(samples_df), desc="Processing samples"):
        seq_hash = row['seq_hash']
        smiles_hash = row['smiles_hash']
        pAff = row['pAff']
        
        # Get protein sequence
        if seq_hash not in seq_hash_to_seq:
            continue
        seq = seq_hash_to_seq[seq_hash]
        
        # Extract protein features
        protein_features = extract_protein_features_from_sequence(seq)
        
        # For validation data, we have drug-receptor pairs
        # We'll treat the protein as both receptor and target (same protein)
        # This is a simplification - in reality, we'd need to identify which is receptor vs target
        
        # Create receptor features (same as target for now)
        rec_features = {f"rec_{k}": v for k, v in protein_features.items()}
        tar_features = {f"tar_{k}": v for k, v in protein_features.items()}
        
        # Get drug name
        drug_name = smiles_hash_to_drug.get(smiles_hash, 'UNKNOWN')
        
        # Get drug embeddings if available
        drug_features = {}
        if drug_embeds is not None:
            drug_row = drug_embeds[drug_embeds['drug'] == drug_name]
            if len(drug_row) > 0:
                drug_embed_cols = [c for c in drug_embeds.columns if c.startswith('embed_')]
                for col in drug_embed_cols:
                    drug_features[f"drug_{col}"] = drug_row[col].iloc[0]
        
        # Create row
        result_row = {
            'Receptor_Gene': row.get('target_name', 'Unknown'),
            'Receptor_UniProt': f"VAL_{seq_hash[:8]}",  # Synthetic UniProt ID
            'Drug': drug_name,
            'Target_Gene': row.get('target_name', 'Unknown'),
            'Target_UniProt': f"VAL_{seq_hash[:8]}",  # Synthetic UniProt ID
            **rec_features,
            **tar_features,
            **drug_features,
            'pAff': pAff,
            'affinity_type': row.get('affinity_type', 'Unknown'),
            'source': 'validation'
        }
        
        rows.append(result_row)
    
    df = pd.DataFrame(rows)
    print(f"\nConverted {len(df)} samples to feature format")
    print(f"  Columns: {len(df.columns)}")
    print(f"  Feature columns: {len([c for c in df.columns if c.startswith(('rec_', 'tar_', 'drug_'))])}")
    
    return df

def map_ligand_to_drug(ligand_name: str) -> str:
    """Map ligand name to drug name."""
    ligand_lower = ligand_name.lower()
    
    # Common mappings
    if 'ibuprofen' in ligand_lower:
        return 'IBUPROFEN'
    elif 'naproxen' in ligand_lower:
        return 'NAPROXEN'
    elif 'aspirin' in ligand_lower or 'acetylsalicylic' in ligand_lower:
        return 'ASPIRIN'
    elif 'celecoxib' in ligand_lower:
        return 'CELECOXIB'
    elif 'diclofenac' in ligand_lower:
        return 'DICLOFENAC'
    elif 'indomethacin' in ligand_lower:
        return 'INDOMETHACIN'
    elif 'meloxicam' in ligand_lower:
        return 'MELOXICAM'
    elif 'piroxicam' in ligand_lower:
        return 'PIROXICAM'
    elif 'acetaminophen' in ligand_lower or 'paracetamol' in ligand_lower:
        return 'ACETAMINOPHEN'
    else:
        return 'UNKNOWN'

def combine_datasets(
    existing_data_path: Path,
    validation_data_path: Path,
    drug_embeddings_path: Optional[Path] = None,
    pAff_threshold: float = 6.0
) -> pd.DataFrame:
    """Combine existing and validation training data."""
    print("\n" + "=" * 80)
    print("COMBINING TRAINING DATASETS")
    print("=" * 80)
    
    # Load existing data
    print(f"\nLoading existing data from {existing_data_path}...")
    existing_df = pd.read_parquet(existing_data_path)
    print(f"  Existing samples: {len(existing_df)}")
    print(f"  Columns: {len(existing_df.columns)}")
    
    # Convert validation data
    validation_df = convert_validation_data_to_features(
        validation_data_path,
        drug_embeddings_path
    )
    
    # Align columns
    print("\nAligning columns...")
    all_columns = set(existing_df.columns) | set(validation_df.columns)
    
    # Add missing columns to existing data
    for col in all_columns:
        if col not in existing_df.columns:
            if col in ['pAff', 'affinity_type', 'source']:
                existing_df[col] = np.nan
            else:
                existing_df[col] = 0.0
    
    # Add missing columns to validation data
    for col in all_columns:
        if col not in validation_df.columns:
            if col in ['pAff', 'affinity_type', 'source']:
                validation_df[col] = np.nan
            else:
                validation_df[col] = 0.0
    
    # Reorder columns to match
    common_cols = [c for c in existing_df.columns if c in validation_df.columns]
    existing_df = existing_df[common_cols]
    validation_df = validation_df[common_cols]
    
    # Combine
    print("\nCombining datasets...")
    combined_df = pd.concat([existing_df, validation_df], ignore_index=True)
    print(f"  Combined samples: {len(combined_df)}")
    print(f"    Existing: {len(existing_df)}")
    print(f"    Validation: {len(validation_df)}")
    
    # Create binary labels from pAff
    print(f"\nCreating binary labels (pAff threshold: {pAff_threshold})...")
    combined_df['label'] = (combined_df['pAff'] > pAff_threshold).astype(float)
    
    # Fill NaN labels with 0 (for existing data without pAff)
    combined_df['label'] = combined_df['label'].fillna(0.0)
    
    print(f"  Positive labels: {combined_df['label'].sum():.0f} ({combined_df['label'].mean()*100:.1f}%)")
    print(f"  Negative labels: {(combined_df['label']==0).sum():.0f} ({(1-combined_df['label'].mean())*100:.1f}%)")
    
    return combined_df

def main():
    parser = argparse.ArgumentParser(description="Combine training data")
    parser.add_argument("--existing_data", type=Path, default=PAIR_FEATS,
                        help="Path to existing training data")
    parser.add_argument("--validation_data", type=Path, default=Path("outputs/validation_training"),
                        help="Path to validation training data")
    parser.add_argument("--drug_embeddings", type=Path, default=Path("models/drug_embeddings.parquet"),
                        help="Path to drug embeddings")
    parser.add_argument("--pAff_threshold", type=float, default=6.0,
                        help="pAff threshold for binary labels")
    parser.add_argument("--output", type=Path, default=AUGMENTED_PAIR_FEATS_WITH_LABELS,
                        help="Output path for combined data")
    
    args = parser.parse_args()
    
    ensure_dirs()
    
    # Combine datasets
    combined_df = combine_datasets(
        args.existing_data,
        args.validation_data,
        args.drug_embeddings if args.drug_embeddings.exists() else None,
        args.pAff_threshold
    )
    
    # Save
    print(f"\nSaving combined dataset to {args.output}...")
    combined_df.to_parquet(args.output, index=False)
    
    # Save without labels too
    output_no_labels = args.output.parent / f"{args.output.stem.replace('_with_labels', '')}.parquet"
    combined_df_no_labels = combined_df.drop(columns=['label', 'pAff', 'affinity_type', 'source'], errors='ignore')
    combined_df_no_labels.to_parquet(output_no_labels, index=False)
    
    print("\n" + "=" * 80)
    print("COMBINING COMPLETE")
    print("=" * 80)
    print(f"\nOutput files:")
    print(f"  With labels: {args.output}")
    print(f"  Without labels: {output_no_labels}")
    print(f"\nTotal samples: {len(combined_df)}")
    print(f"  Existing: {len(combined_df[combined_df.get('source', '') != 'validation'])}")
    print(f"  Validation: {len(combined_df[combined_df.get('source', '') == 'validation'])}")

if __name__ == "__main__":
    main()

