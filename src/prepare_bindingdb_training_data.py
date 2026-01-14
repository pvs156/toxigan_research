#!/usr/bin/env python3
"""
Extract training data from BindingDB NSAID dataset.

This script:
1. Parses all TSV files in data/Bindingdb_NSAID
2. Extracts SMILES, protein sequences, and binding affinities
3. Converts affinities to pAff (negative log10)
4. Generates protein embeddings and ligand graphs
5. Creates a training dataset compatible with existing pipeline (102 features)

Key difference from validation data:
- BindingDB has 269 columns, but we only extract what we need
- We generate the same 102 features: 51 receptor + 51 target
- For drug-receptor pairs, we use the same protein for both receptor and target
"""

import os
import sys
import json
import hashlib
import argparse
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from collections import defaultdict

import pandas as pd
import numpy as np
from rdkit import Chem
from tqdm import tqdm

# Add src to path
sys.path.append(str(Path(__file__).parent))
try:
    from config import *
    from utils_common import compute_smiles_hash, compute_sequence_hash
    from run_step1 import ProteinFeatureExtractor
    from run_step2 import MolecularGraphExtractor
except ImportError:
    from src.config import *
    from src.utils_common import compute_smiles_hash, compute_sequence_hash
    from src.run_step1 import ProteinFeatureExtractor
    from src.run_step2 import MolecularGraphExtractor

# Output paths
OUTPUT_DIR = Path("outputs/bindingdb_training")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
SAMPLES_FILE = OUTPUT_DIR / "samples.parquet"
MANIFEST_FILE = OUTPUT_DIR / "manifest.json"

# Device for feature extraction
DEVICE = "cuda" if os.environ.get("CUDA_VISIBLE_DEVICES") else "cpu"

def convert_to_paff(value: float, unit: str = 'nM') -> float:
    """Convert binding affinity to pAff (negative log10)."""
    if pd.isna(value) or value <= 0:
        return np.nan
    
    # Convert to M
    if unit == 'nM':
        value_m = value * 1e-9
    elif unit == 'uM':
        value_m = value * 1e-6
    elif unit == 'mM':
        value_m = value * 1e-3
    else:  # Assume already in M
        value_m = value
    
    # pAff = -log10(Kd/Ki/IC50/EC50 in M)
    return -np.log10(value_m)

def safe_float(value):
    """Safely convert value to float, handling strings like '>10000'."""
    if pd.isna(value):
        return None
    try:
        if isinstance(value, str):
            # Remove '>' prefix and other non-numeric characters except decimal point and minus
            value = value.replace('>', '').replace('<', '').replace('=', '')
            value = ''.join(c for c in value if c.isdigit() or c in '.-')
            if not value:
                return None
        return float(value)
    except (ValueError, TypeError):
        return None

def extract_affinity_value(row: pd.Series) -> Tuple[Optional[float], Optional[str]]:
    """Extract binding affinity value and type from a row."""
    # Priority: Ki > Kd > IC50 > EC50
    ki_val = safe_float(row.get('Ki (nM)'))
    if ki_val is not None and ki_val > 0:
        return ki_val, 'Ki'
    
    kd_val = safe_float(row.get('Kd (nM)'))
    if kd_val is not None and kd_val > 0:
        return kd_val, 'Kd'
    
    ic50_val = safe_float(row.get('IC50 (nM)'))
    if ic50_val is not None and ic50_val > 0:
        return ic50_val, 'IC50'
    
    ec50_val = safe_float(row.get('EC50 (nM)'))
    if ec50_val is not None and ec50_val > 0:
        return ec50_val, 'EC50'
    
    return None, None

def parse_bindingdb_file(file_path: Path) -> pd.DataFrame:
    """Parse a BindingDB TSV file and extract relevant data."""
    print(f"  Parsing {file_path.name}...")
    
    try:
        df = pd.read_csv(file_path, sep='\t', low_memory=False)
    except Exception as e:
        print(f"  Error reading {file_path.name}: {e}")
        return pd.DataFrame()
    
    # Extract key columns (ignore the other 260+ metadata columns)
    required_cols = [
        'Ligand SMILES',
        'BindingDB Ligand Name',
        'Target Name',
        'Ki (nM)',
        'IC50 (nM)',
        'Kd (nM)',
        'EC50 (nM)',
    ]
    
    # Check for protein sequence column (varies by file)
    seq_col = None
    for col in df.columns:
        if 'Target Chain Sequence' in col or 'Sequence' in col:
            seq_col = col
            break
    
    if seq_col:
        required_cols.append(seq_col)
    
    # Check which columns exist
    missing_cols = [c for c in required_cols if c not in df.columns]
    if missing_cols:
        print(f"  Warning: Missing columns: {missing_cols}")
    
    # Extract available columns
    available_cols = [c for c in required_cols if c in df.columns]
    if not available_cols:
        print(f"  Error: No required columns found in {file_path.name}")
        return pd.DataFrame()
    
    # Extract data
    rows = []
    for idx, row in df.iterrows():
        # Get SMILES
        smiles = row.get('Ligand SMILES', '')
        if pd.isna(smiles) or not smiles:
            continue
        
        # Get protein sequence
        if seq_col:
            seq = row.get(seq_col, '')
        else:
            seq = ''
        
        if pd.isna(seq) or not seq or len(seq) < 50:
            # Skip if no sequence or too short
            continue
        
        # Get binding affinity
        affinity_val, affinity_type = extract_affinity_value(row)
        if affinity_val is None:
            continue
        
        # Convert to pAff
        pAff = convert_to_paff(affinity_val, 'nM')
        if pd.isna(pAff):
            continue
        
        # Get drug name
        drug_name = row.get('BindingDB Ligand Name', 'UNKNOWN')
        if pd.isna(drug_name):
            drug_name = 'UNKNOWN'
        
        # Get target name
        target_name = row.get('Target Name', 'UNKNOWN')
        if pd.isna(target_name):
            target_name = 'UNKNOWN'
        
        # Compute hashes
        smiles_hash = compute_smiles_hash(smiles)
        seq_hash = compute_sequence_hash(seq)
        
        rows.append({
            'smiles': smiles,
            'smiles_hash': smiles_hash,
            'drug_name': str(drug_name),
            'sequence': seq,
            'seq_hash': seq_hash,
            'target_name': str(target_name),
            'affinity_value': affinity_val,
            'affinity_type': affinity_type,
            'pAff': pAff,
            'source_file': file_path.name
        })
    
    result_df = pd.DataFrame(rows)
    print(f"  Extracted {len(result_df)} valid samples")
    return result_df

def main():
    parser = argparse.ArgumentParser(description="Extract training data from BindingDB NSAID dataset")
    parser.add_argument("--data_dir", type=str, default="data/Bindingdb_NSAID",
                       help="Directory containing BindingDB TSV files")
    parser.add_argument("--output_dir", type=str, default="outputs/bindingdb_training",
                       help="Output directory for training data")
    args = parser.parse_args()
    
    data_dir = Path(args.data_dir)
    OUTPUT_DIR = Path(args.output_dir)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    if not data_dir.exists():
        print(f"Error: Data directory {data_dir} does not exist")
        return
    
    print("=" * 80)
    print("EXTRACTING TRAINING DATA FROM BINDINGDB NSAID DATASET")
    print("=" * 80)
    
    # Find all TSV files
    tsv_files = sorted(data_dir.glob("*.tsv"))
    if not tsv_files:
        print(f"Error: No TSV files found in {data_dir}")
        return
    
    print(f"\nFound {len(tsv_files)} TSV files")
    
    # Parse all files
    print("\nParsing files...")
    all_samples = []
    for tsv_file in tsv_files:
        samples_df = parse_bindingdb_file(tsv_file)
        if len(samples_df) > 0:
            all_samples.append(samples_df)
    
    if not all_samples:
        print("Error: No valid samples extracted")
        return
    
    # Combine all samples
    combined_df = pd.concat(all_samples, ignore_index=True)
    print(f"\nTotal samples extracted: {len(combined_df)}")
    
    # Remove duplicates (same drug-receptor pair)
    print("\nRemoving duplicates...")
    initial_count = len(combined_df)
    combined_df = combined_df.drop_duplicates(subset=['smiles_hash', 'seq_hash'], keep='first')
    final_count = len(combined_df)
    print(f"  Removed {initial_count - final_count} duplicates")
    print(f"  Final samples: {final_count}")
    
    # Statistics
    print("\nDataset statistics:")
    print(f"  Unique drugs: {combined_df['drug_name'].nunique()}")
    print(f"  Unique targets: {combined_df['target_name'].nunique()}")
    print(f"  Unique protein sequences: {combined_df['seq_hash'].nunique()}")
    print(f"  Unique SMILES: {combined_df['smiles_hash'].nunique()}")
    print(f"\n  pAff range: {combined_df['pAff'].min():.2f} - {combined_df['pAff'].max():.2f}")
    print(f"  pAff mean: {combined_df['pAff'].mean():.2f}")
    print(f"  pAff median: {combined_df['pAff'].median():.2f}")
    
    # Affinity type distribution
    print(f"\n  Affinity type distribution:")
    for aff_type in ['Ki', 'Kd', 'IC50', 'EC50']:
        count = (combined_df['affinity_type'] == aff_type).sum()
        if count > 0:
            print(f"    {aff_type}: {count}")
    
    # Generate protein embeddings
    print("\n" + "=" * 80)
    print("GENERATING PROTEIN EMBEDDINGS")
    print("=" * 80)
    
    protein_manifest = []
    unique_sequences = combined_df[['seq_hash', 'sequence']].drop_duplicates()
    
    # Initialize protein extractor
    try:
        extractor = ProteinFeatureExtractor(device=DEVICE)
        import logging
        logger = logging.getLogger("protein_extractor")
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter('%(message)s'))
            logger.addHandler(handler)
        extractor.logger = logger
        extractor.load_model()
    except Exception as e:
        print(f"Error initializing protein extractor: {e}")
        return
    
    for idx, row in tqdm(unique_sequences.iterrows(), total=len(unique_sequences), desc="Generating embeddings"):
        seq_hash = row['seq_hash']
        seq = row['sequence']
        
        # Check cache locations
        embedding_path = Path("outputs/protein_step/cache") / f"{seq_hash}.npz"
        if not embedding_path.exists():
            embedding_path = Path("outputs/protein_step/cache/prot") / f"{seq_hash}.npz"
        
        if not embedding_path.exists():
            # Generate embedding
            try:
                embedding = extractor.extract_embedding(seq)
                if embedding is not None:
                    embedding_path.parent.mkdir(parents=True, exist_ok=True)
                    np.savez_compressed(embedding_path, embedding=embedding, sequence=seq)
            except Exception as e:
                print(f"  Error generating embedding for {seq_hash}: {e}")
                continue
        
        if embedding_path.exists():
            protein_manifest.append({
                'seq_hash': seq_hash,
                'sequence': seq,
                'embedding_path': str(embedding_path)
            })
    
    protein_manifest_df = pd.DataFrame(protein_manifest)
    print(f"  Generated {len(protein_manifest_df)} protein embeddings")
    
    # Generate ligand graphs
    print("\n" + "=" * 80)
    print("GENERATING LIGAND GRAPHS")
    print("=" * 80)
    
    ligand_manifest = []
    unique_smiles = combined_df[['smiles_hash', 'smiles']].drop_duplicates()
    
    # Initialize molecular graph extractor
    try:
        mol_extractor = MolecularGraphExtractor()
    except Exception as e:
        print(f"Error initializing molecular graph extractor: {e}")
        return
    
    for idx, row in tqdm(unique_smiles.iterrows(), total=len(unique_smiles), desc="Generating graphs"):
        smiles_hash = row['smiles_hash']
        smiles = row['smiles']
        
        # Check cache (try multiple locations)
        graph_path = Path("outputs/ligand_step/cache/lig") / f"{smiles_hash}.pt"
        if not graph_path.exists():
            graph_path = Path("outputs/ligand_step/cache/mol") / f"{smiles_hash}.pt"
        
        if not graph_path.exists():
            # Generate graph
            try:
                graph_data, qc_flag, metadata = mol_extractor.process_smiles(smiles)
                if graph_data is not None:
                    graph_path.parent.mkdir(parents=True, exist_ok=True)
                    import torch
                    torch.save({'data': graph_data, 'metadata': metadata, 'qc_flag': qc_flag}, graph_path)
            except Exception as e:
                print(f"  Error generating graph for {smiles_hash}: {e}")
                continue
        
        if graph_path.exists():
            ligand_manifest.append({
                'smiles_hash': smiles_hash,
                'smiles': smiles,
                'graph_path': str(graph_path)
            })
    
    ligand_manifest_df = pd.DataFrame(ligand_manifest)
    print(f"  Generated {len(ligand_manifest_df)} ligand graphs")
    
    # Save samples and manifest
    print("\n" + "=" * 80)
    print("SAVING RESULTS")
    print("=" * 80)
    
    combined_df.to_parquet(SAMPLES_FILE, index=False)
    print(f"  Samples saved to: {SAMPLES_FILE}")
    
    manifest = {
        'samples_file': str(SAMPLES_FILE),
        'num_samples': len(combined_df),
        'num_proteins': len(protein_manifest_df),
        'num_ligands': len(ligand_manifest_df),
        'protein_manifest': protein_manifest_df.to_dict('records'),
        'ligand_manifest': ligand_manifest_df.to_dict('records')
    }
    
    with open(MANIFEST_FILE, 'w') as f:
        json.dump(manifest, f, indent=2)
    print(f"  Manifest saved to: {MANIFEST_FILE}")
    
    print("\n" + "=" * 80)
    print("EXTRACTION COMPLETE")
    print("=" * 80)
    print(f"\nNext steps:")
    print(f"  1. Use this data with src/combine_training_data.py to merge with existing data")
    print(f"  2. The data will be converted to 102 features (51 receptor + 51 target)")
    print(f"  3. Binary labels will be created based on pAff threshold (default: 6.0)")

if __name__ == "__main__":
    main()

