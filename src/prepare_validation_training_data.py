#!/usr/bin/env python3
"""
Extract training data from validation affinity files (data_set_3).

This script:
1. Parses all TSV files in data/data_set_3
2. Extracts SMILES, protein sequences, and binding affinities
3. Converts affinities to pAff (negative log10)
4. Generates protein embeddings and ligand graphs
5. Creates a training dataset compatible with existing pipeline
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
# Defer torch import until needed
from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold

# Add src to path
sys.path.append(str(Path(__file__).parent))
try:
    from config import *
    from utils_common import *
    from run_step1 import ProteinFeatureExtractor
    from run_step2 import MolecularGraphExtractor
except ImportError:
    from config import *
    from utils_common import *
    from src.run_step1 import ProteinFeatureExtractor
    from src.run_step2 import MolecularGraphExtractor

# Use existing hash functions from utils_common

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

def extract_affinity_value(row: pd.Series) -> Tuple[Optional[float], Optional[str]]:
    """Extract binding affinity value and type from a row."""
    def safe_float(value):
        """Safely convert value to float."""
        if pd.isna(value):
            return None
        try:
            if isinstance(value, str):
                # Remove any non-numeric characters except decimal point and minus
                value = ''.join(c for c in value if c.isdigit() or c in '.-')
            return float(value)
        except (ValueError, TypeError):
            return None
    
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

def parse_validation_file(file_path: Path) -> pd.DataFrame:
    """Parse a validation TSV file and extract relevant data."""
    print(f"  Parsing {file_path.name}...")
    
    df = pd.read_csv(file_path, sep='\t')
    
    # Extract key columns
    results = []
    for idx, row in df.iterrows():
        # Extract SMILES
        smiles = row.get('Ligand SMILES', '')
        if pd.isna(smiles) or not smiles:
            continue
        
        # Extract protein sequence
        seq = row.get('BindingDB Target Chain  Sequence', '')
        if pd.isna(seq) or not seq:
            continue
        
        # Extract target name
        target_name = row.get('Target Name Assigned by Curator or DataSource', 'Unknown')
        
        # Extract affinity
        affinity_value, affinity_type = extract_affinity_value(row)
        if affinity_value is None:
            continue
        
        # Convert to pAff
        pAff = convert_to_paff(affinity_value, 'nM')
        if pd.isna(pAff):
            continue
        
        # Extract metadata
        ligand_name = row.get('BindingDB Ligand Name', 'Unknown')
        pdb_id = row.get('PDB ID(s) for Ligand-Target Complex', '')
        uniprot_id = row.get('UniProt (SwissProt) Primary ID of Target Chain', '')
        
        results.append({
            'smiles': smiles,
            'protein_sequence': seq,
            'target_name': target_name,
            'ligand_name': ligand_name,
            'affinity_value': affinity_value,
            'affinity_type': affinity_type,
            'pAff': pAff,
            'pdb_id': pdb_id,
            'uniprot_id': uniprot_id,
            'source_file': file_path.name
        })
    
    return pd.DataFrame(results)

def get_receptor_sequences() -> Dict[str, str]:
    """Get sequences for the 6 receptors we need."""
    # We'll fetch these from UniProt or use sequences from validation files
    # For now, we'll extract them from the validation files
    
    receptors = {
        'ESR1': None,  # We already have this
        'ESR2': None,  # We already have this
        'AR': None,    # We already have this
        'PR': None,    # Progesterone Receptor
        'ERRγ': None,  # Estrogen-Related Receptor gamma
        'SHBG': None   # Sex hormone-binding globulin
    }
    
    # Try to extract from validation files
    data_dir = Path("data/data_set_3")
    
    # ERRγ from 1S9P-DES
    errg_file = data_dir / "1S9P-DES_Validation_Affinities.tsv"
    if errg_file.exists():
        df = pd.read_csv(errg_file, sep='\t', nrows=1)
        if 'BindingDB Target Chain  Sequence' in df.columns:
            seq = df['BindingDB Target Chain  Sequence'].iloc[0]
            if pd.notna(seq) and seq:
                receptors['ERRγ'] = seq
    
    # SHBG from 1F5F-DHT or 1LHU-EST
    shbg_file = data_dir / "1F5F-DHT_Validation_Affinities.tsv"
    if shbg_file.exists():
        df = pd.read_csv(shbg_file, sep='\t', nrows=1)
        if 'BindingDB Target Chain  Sequence' in df.columns:
            seq = df['BindingDB Target Chain  Sequence'].iloc[0]
            if pd.notna(seq) and seq:
                receptors['SHBG'] = seq
    
    # PR from 1ZUC-T98 or 2W8Y-486
    pr_file = data_dir / "1ZUC-T98_Validation_Affinities.tsv"
    if pr_file.exists():
        df = pd.read_csv(pr_file, sep='\t', nrows=1)
        if 'BindingDB Target Chain  Sequence' in df.columns:
            seq = df['BindingDB Target Chain  Sequence'].iloc[0]
            if pd.notna(seq) and seq:
                receptors['PR'] = seq
    
    # AR from 1XOW-R18 or 3B67-B67
    ar_file = data_dir / "1XOW-R18_Validation_Affinities.tsv"
    if ar_file.exists():
        df = pd.read_csv(ar_file, sep='\t', nrows=1)
        if 'BindingDB Target Chain  Sequence' in df.columns:
            seq = df['BindingDB Target Chain  Sequence'].iloc[0]
            if pd.notna(seq) and seq:
                receptors['AR'] = seq
    
    # ESR from 2J7X-EST
    esr_file = data_dir / "2J7X-EST_Validation_Affinities.tsv"
    if esr_file.exists():
        df = pd.read_csv(esr_file, sep='\t', nrows=1)
        if 'BindingDB Target Chain  Sequence' in df.columns:
            seq = df['BindingDB Target Chain  Sequence'].iloc[0]
            if pd.notna(seq) and seq:
                # This might be ESR1 or ESR2, we'll need to check
                receptors['ESR1'] = seq  # Assume ESR1 for now
    
    return receptors

def main():
    parser = argparse.ArgumentParser(description="Extract training data from validation files")
    parser.add_argument("--data_dir", type=Path, default=Path("data/data_set_3"),
                       help="Directory containing validation TSV files")
    parser.add_argument("--output_dir", type=Path, default=Path("outputs/validation_training"),
                       help="Output directory for training data")
    parser.add_argument("--protein_dir", type=Path, default=Path("outputs/protein_step"),
                       help="Directory for protein embeddings")
    parser.add_argument("--ligand_dir", type=Path, default=Path("outputs/ligand_step"),
                       help="Directory for ligand graphs")
    
    args = parser.parse_args()
    
    # Create output directories
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "cache").mkdir(exist_ok=True)
    (args.output_dir / "cache" / "prot").mkdir(exist_ok=True)
    (args.output_dir / "cache" / "lig").mkdir(exist_ok=True)
    
    print("=" * 80)
    print("EXTRACTING TRAINING DATA FROM VALIDATION FILES")
    print("=" * 80)
    
    # Parse all validation files
    print(f"\nParsing validation files from {args.data_dir}...")
    all_data = []
    
    for tsv_file in sorted(args.data_dir.glob("*.tsv")):
        try:
            df = parse_validation_file(tsv_file)
            if len(df) > 0:
                all_data.append(df)
                print(f"  Extracted {len(df)} samples from {tsv_file.name}")
        except Exception as e:
            print(f"  Error parsing {tsv_file.name}: {e}")
    
    if not all_data:
        print("ERROR: No data extracted!")
        return
    
    # Combine all data
    combined_df = pd.concat(all_data, ignore_index=True)
    print(f"\nTotal samples extracted: {len(combined_df)}")
    
    # Remove duplicates (same SMILES + protein sequence)
    print("Removing duplicates...")
    initial_count = len(combined_df)
    combined_df = combined_df.drop_duplicates(subset=['smiles', 'protein_sequence'], keep='first')
    print(f"  Removed {initial_count - len(combined_df)} duplicates")
    print(f"  Final count: {len(combined_df)}")
    
    # Generate hashes
    print("\nGenerating hashes...")
    combined_df['smiles_hash'] = combined_df['smiles'].apply(compute_smiles_hash)
    combined_df['seq_hash'] = combined_df['protein_sequence'].apply(lambda s: compute_sequence_hash(s, ESM2_MODEL_NAME))
    
    # Generate protein embeddings
    print("\nGenerating protein embeddings...")
    protein_manifest = []
    unique_seqs = combined_df[['seq_hash', 'protein_sequence']].drop_duplicates()
    
    for idx, row in unique_seqs.iterrows():
        seq_hash = row['seq_hash']
        seq = row['protein_sequence']
        
        # Check if embedding already exists (try multiple locations)
        embedding_path = args.protein_dir / "cache" / "prot" / f"{seq_hash}.npz"
        if not embedding_path.exists():
            embedding_path = Path("outputs/protein_step/cache/prot") / f"{seq_hash}.npz"
        
        if not embedding_path.exists():
            # Generate embedding
            try:
                extractor = ProteinFeatureExtractor(device=DEVICE)
                # Create a simple logger
                import logging
                logger = logging.getLogger("protein_extractor")
                logger.setLevel(logging.INFO)
                if not logger.handlers:
                    handler = logging.StreamHandler()
                    handler.setFormatter(logging.Formatter('%(message)s'))
                    logger.addHandler(handler)
                extractor.logger = logger
                extractor.load_model()
                embedding = extractor.extract_embedding(seq)
                if embedding is not None:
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
    print("\nGenerating ligand graphs...")
    ligand_manifest = []
    unique_smiles = combined_df[['smiles_hash', 'smiles']].drop_duplicates()
    
    for idx, row in unique_smiles.iterrows():
        smiles_hash = row['smiles_hash']
        smiles = row['smiles']
        
        # Check if graph already exists (try multiple locations)
        graph_path = args.ligand_dir / "cache" / "lig" / f"{smiles_hash}.pt"
        if not graph_path.exists():
            graph_path = Path("outputs/ligand_step/cache/lig") / f"{smiles_hash}.pt"
        
        if not graph_path.exists():
            # Generate graph
            try:
                extractor = MolecularGraphExtractor()
                # Create a simple logger
                import logging
                logger = logging.getLogger("ligand_extractor")
                logger.setLevel(logging.INFO)
                if not logger.handlers:
                    handler = logging.StreamHandler()
                    handler.setFormatter(logging.Formatter('%(message)s'))
                    logger.addHandler(handler)
                extractor.logger = logger
                graph_data, qc_flag, metadata = extractor.process_smiles(smiles)
                if graph_data is not None:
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
    
    # Create samples dataframe
    print("\nCreating samples dataframe...")
    samples = []
    
    for idx, row in combined_df.iterrows():
        seq_hash = row['seq_hash']
        smiles_hash = row['smiles_hash']
        
        # Check if both embedding and graph exist
        if seq_hash in protein_manifest_df['seq_hash'].values and \
           smiles_hash in ligand_manifest_df['smiles_hash'].values:
            samples.append({
                'seq_hash': seq_hash,
                'smiles_hash': smiles_hash,
                'pAff': row['pAff'],
                'affinity_type': row['affinity_type'],
                'affinity_value': row['affinity_value'],
                'target_name': row['target_name'],
                'ligand_name': row['ligand_name'],
                'source_file': row['source_file']
            })
    
    samples_df = pd.DataFrame(samples)
    print(f"  Created {len(samples_df)} samples")
    
    # Save outputs
    print("\nSaving outputs...")
    samples_df.to_parquet(args.output_dir / "samples.parquet", index=False)
    protein_manifest_df.to_parquet(args.output_dir / "protein_manifest.parquet", index=False)
    ligand_manifest_df.to_parquet(args.output_dir / "ligand_manifest.parquet", index=False)
    
    # Save summary
    summary = {
        'total_samples': len(samples_df),
        'unique_proteins': len(protein_manifest_df),
        'unique_ligands': len(ligand_manifest_df),
        'affinity_types': samples_df['affinity_type'].value_counts().to_dict(),
        'targets': samples_df['target_name'].value_counts().to_dict(),
        'pAff_range': {
            'min': float(samples_df['pAff'].min()),
            'max': float(samples_df['pAff'].max()),
            'mean': float(samples_df['pAff'].mean()),
            'std': float(samples_df['pAff'].std())
        }
    }
    
    with open(args.output_dir / "summary.json", 'w') as f:
        json.dump(summary, f, indent=2)
    
    print("\n" + "=" * 80)
    print("TRAINING DATA EXTRACTION COMPLETE")
    print("=" * 80)
    print(f"\nSummary:")
    print(f"  Total samples: {summary['total_samples']}")
    print(f"  Unique proteins: {summary['unique_proteins']}")
    print(f"  Unique ligands: {summary['unique_ligands']}")
    print(f"  pAff range: {summary['pAff_range']['min']:.2f} - {summary['pAff_range']['max']:.2f}")
    print(f"  pAff mean: {summary['pAff_range']['mean']:.2f} ± {summary['pAff_range']['std']:.2f}")
    print(f"\nOutput directory: {args.output_dir}")

if __name__ == "__main__":
    main()

