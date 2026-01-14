#!/usr/bin/env python3
"""
Combine all training data sources: existing, validation, and BindingDB.

This script:
1. Loads existing training data (pair_features_augmented_with_paff.parquet)
2. Loads validation training data (from outputs/validation_training/)
3. Loads BindingDB training data (from outputs/bindingdb_training/)
4. Converts all to same feature format (102 features: 51 receptor + 51 target)
5. Creates binary labels from pAff
6. Saves combined dataset for training
"""

import sys
import json
import argparse
from pathlib import Path
from typing import Dict, List, Tuple, Optional

import pandas as pd
import numpy as np
from tqdm import tqdm

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Define AAC function locally
AA = list("ACDEFGHIKLMNPQRSTVWY")

def aac(seq: str) -> np.ndarray:
    """Calculate Amino Acid Composition."""
    counts = np.array([seq.count(aa) for aa in AA], dtype=float)
    total = counts.sum()
    if total == 0:
        return np.zeros(len(AA), dtype=float)
    return counts / total

# Output paths
INTERIM = Path("data/interim")
INTERIM.mkdir(parents=True, exist_ok=True)
OUTPUT_FILE = INTERIM / "pair_features_all_sources.parquet"

def load_protein_embedding(embedding_path: Path) -> Optional[np.ndarray]:
    """Load protein embedding from npz file."""
    try:
        data = np.load(embedding_path)
        if 'embedding' in data:
            embedding = data['embedding']
        elif len(data.files) == 1:
            embedding = data[data.files[0]]
        else:
            return None
        
        # Reduce embedding to ~30 dims (same as existing pipeline)
        # For now, just take first 30 dims or use PCA if needed
        if embedding.shape[0] > 30:
            embedding = embedding[:30]
        elif embedding.shape[0] < 30:
            # Pad with zeros
            padding = np.zeros(30 - embedding.shape[0])
            embedding = np.concatenate([embedding, padding])
        
        return embedding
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

def convert_bindingdb_data_to_features(bindingdb_dir: Path) -> pd.DataFrame:
    """Convert BindingDB training data to feature format."""
    print("\n" + "=" * 80)
    print("CONVERTING BINDINGDB DATA TO FEATURE FORMAT")
    print("=" * 80)
    
    # Load BindingDB data
    samples_path = bindingdb_dir / "samples.parquet"
    manifest_path = bindingdb_dir / "manifest.json"
    
    if not samples_path.exists():
        raise FileNotFoundError(f"BindingDB samples not found: {samples_path}")
    
    print(f"\nLoading BindingDB data from {bindingdb_dir}...")
    samples_df = pd.read_parquet(samples_path)
    
    # Load manifest
    if manifest_path.exists():
        with open(manifest_path, 'r') as f:
            manifest = json.load(f)
        protein_manifest = pd.DataFrame(manifest.get('protein_manifest', []))
    else:
        # Try to find protein embeddings from cache
        protein_manifest = []
        unique_seqs = samples_df[['seq_hash', 'sequence']].drop_duplicates()
        for idx, row in unique_seqs.iterrows():
            seq_hash = row['seq_hash']
            seq = row['sequence']
            embedding_path = Path("outputs/protein_step/cache") / f"{seq_hash}.npz"
            if not embedding_path.exists():
                embedding_path = Path("outputs/protein_step/cache/prot") / f"{seq_hash}.npz"
            if embedding_path.exists():
                protein_manifest.append({
                    'seq_hash': seq_hash,
                    'sequence': seq,
                    'embedding_path': str(embedding_path)
                })
        protein_manifest = pd.DataFrame(protein_manifest)
    
    print(f"  Samples: {len(samples_df)}")
    print(f"  Proteins: {len(protein_manifest)}")
    
    # Create mapping from seq_hash to sequence and embedding
    seq_hash_to_seq = dict(zip(protein_manifest['seq_hash'], protein_manifest['sequence']))
    seq_hash_to_embedding_path = dict(zip(protein_manifest['seq_hash'], protein_manifest['embedding_path']))
    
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
        
        # Load protein embedding
        embedding_path = Path(seq_hash_to_embedding_path.get(seq_hash, ''))
        if not embedding_path.exists():
            continue
        
        embedding = load_protein_embedding(embedding_path)
        if embedding is None:
            continue
        
        # Extract protein features
        protein_features = extract_protein_features_from_sequence(seq)
        
        # Create receptor and target features (same protein for drug-receptor pairs)
        rec_features = {f"rec_{k}": v for k, v in protein_features.items()}
        tar_features = {f"tar_{k}": v for k, v in protein_features.items()}
        
        # Add embedding features (reduced to 30 dims)
        for i in range(30):
            rec_features[f"rec_embed_{i}"] = embedding[i] if i < len(embedding) else 0.0
            tar_features[f"tar_embed_{i}"] = embedding[i] if i < len(embedding) else 0.0
        
        # Create row - match existing data structure
        result_row = {
            'Receptor_Gene': row.get('target_name', 'UNKNOWN'),
            'Receptor_UniProt': f"BDB_{seq_hash[:8]}",  # Synthetic UniProt ID
            'Drug': row.get('drug_name', 'UNKNOWN'),
            'Target_Gene': row.get('target_name', 'UNKNOWN'),
            'Target_UniProt': f"BDB_{seq_hash[:8]}",  # Synthetic UniProt ID
            'pAff': pAff,
            'affinity_type': row.get('affinity_type', 'UNKNOWN'),
            'source': 'bindingdb',
            **rec_features,
            **tar_features
        }
        
        rows.append(result_row)
    
    result_df = pd.DataFrame(rows)
    print(f"\nConverted {len(result_df)} samples to feature format")
    return result_df

def main():
    parser = argparse.ArgumentParser(description="Combine all training data sources")
    parser.add_argument("--existing_data", type=Path, 
                       default=Path("data/interim/pair_features_augmented_with_paff.parquet"),
                       help="Path to existing training data")
    parser.add_argument("--validation_data", type=Path, 
                       default=Path("outputs/validation_training"),
                       help="Path to validation training data directory")
    parser.add_argument("--bindingdb_data", type=Path,
                       default=Path("outputs/bindingdb_training"),
                       help="Path to BindingDB training data directory")
    parser.add_argument("--pAff_threshold", type=float, default=6.0,
                       help="pAff threshold for binary labels")
    parser.add_argument("--output", type=Path, default=OUTPUT_FILE,
                       help="Output path for combined data")
    
    args = parser.parse_args()
    
    print("=" * 80)
    print("COMBINING ALL TRAINING DATA SOURCES")
    print("=" * 80)
    
    all_dfs = []
    
    # 1. Load existing data
    if args.existing_data.exists():
        print(f"\nLoading existing data from {args.existing_data}...")
        existing_df = pd.read_parquet(args.existing_data)
        print(f"  Samples: {len(existing_df)}")
        if 'source' not in existing_df.columns:
            existing_df['source'] = 'existing'
        all_dfs.append(existing_df)
    else:
        print(f"\nWarning: Existing data not found at {args.existing_data}")
    
    # 2. Load validation data (if exists)
    validation_samples = args.validation_data / "samples.parquet"
    if validation_samples.exists():
        print(f"\nLoading validation data from {args.validation_data}...")
        # Use existing combine script logic for validation data
        # For now, skip if not in expected format
        print("  Skipping validation data (use combine_training_data.py first)")
    
    # 3. Load BindingDB data
    if args.bindingdb_data.exists():
        try:
            bindingdb_df = convert_bindingdb_data_to_features(args.bindingdb_data)
            all_dfs.append(bindingdb_df)
        except Exception as e:
            print(f"\nError loading BindingDB data: {e}")
    
    if not all_dfs:
        print("\nError: No data to combine!")
        return
    
    # Combine all data
    print("\n" + "=" * 80)
    print("COMBINING DATASETS")
    print("=" * 80)
    
    # Align columns
    print("\nAligning columns...")
    all_columns = set()
    for df in all_dfs:
        all_columns.update(df.columns)
    
    # Add missing columns to each dataframe
    for df in all_dfs:
        for col in all_columns:
            if col not in df.columns:
                if col in ['pAff']:
                    df[col] = np.nan
                elif col in ['affinity_type', 'source', 'Drug', 'Receptor_Gene', 'Receptor_UniProt', 'Target_Gene', 'Target_UniProt']:
                    df[col] = ''
                else:
                    df[col] = 0.0
    
    # Reorder columns to match existing data structure
    metadata_cols = ['Receptor_Gene', 'Receptor_UniProt', 'Drug', 'Target_Gene', 'Target_UniProt', 'pAff', 'affinity_type', 'source']
    common_cols = sorted([c for c in all_columns if c not in metadata_cols])
    column_order = metadata_cols + common_cols
    
    # Filter to columns that exist in all dataframes
    column_order = [c for c in column_order if c in all_columns]
    
    # Combine
    print("\nCombining datasets...")
    combined_df = pd.concat([df[column_order] for df in all_dfs], ignore_index=True)
    
    print(f"  Combined samples: {len(combined_df)}")
    for df in all_dfs:
        source = df['source'].iloc[0] if 'source' in df.columns else 'unknown'
        print(f"    {source}: {len(df)}")
    
    # Create binary labels from pAff
    print(f"\nCreating binary labels (threshold: pAff > {args.pAff_threshold})...")
    combined_df['label'] = (combined_df['pAff'] > args.pAff_threshold).astype(int)
    
    print(f"  Positive labels: {combined_df['label'].sum()} ({combined_df['label'].mean()*100:.1f}%)")
    print(f"  Negative labels: {(1-combined_df['label']).sum()} ({(1-combined_df['label'].mean())*100:.1f}%)")
    
    # Convert string columns to proper types
    for col in ['Drug', 'Receptor_Gene', 'Receptor_UniProt', 'Target_Gene', 'Target_UniProt', 'affinity_type', 'source']:
        if col in combined_df.columns:
            combined_df[col] = combined_df[col].astype(str).replace('nan', '').replace('None', '')
    
    # Fix any columns with mixed types (object columns that should be strings)
    for col in combined_df.columns:
        if combined_df[col].dtype == 'object':
            # Try to convert to string, handling NaN values
            combined_df[col] = combined_df[col].fillna('').astype(str)
    
    # Save
    print(f"\nSaving combined dataset to {args.output}...")
    combined_df.to_parquet(args.output, index=False)
    
    print("\n" + "=" * 80)
    print("COMBINING COMPLETE")
    print("=" * 80)
    print(f"\nOutput file: {args.output}")
    print(f"Total samples: {len(combined_df)}")
    print(f"Feature columns: {len([c for c in combined_df.columns if c.startswith(('rec_', 'tar_'))])}")

if __name__ == "__main__":
    main()

