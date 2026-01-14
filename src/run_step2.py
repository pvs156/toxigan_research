#!/usr/bin/env python3
"""
Stage 2: Ligand Feature Extraction using 3D molecular graphs.

Extracts 3D molecular graphs from SMILES strings using RDKit and PyTorch Geometric.
"""
import os
import sys
import json
import time
import argparse
import multiprocessing as mp
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from collections import defaultdict

import pandas as pd
import numpy as np
import torch
from torch_geometric.data import Data
from rdkit import Chem
from rdkit.Chem import AllChem, Descriptors, rdMolDescriptors
from rdkit.Chem.rdForceFieldHelpers import UFFOptimizeMolecule, MMFFOptimizeMolecule
from tqdm import tqdm

# Add src to path
sys.path.append(str(Path(__file__).parent))
try:
    from .config import *
    from .utils_common import *
except ImportError:
    from config import *
    from utils_common import *

class MolecularGraphExtractor:
    """Extract 3D molecular graphs from SMILES strings."""
    
    def __init__(self, max_atoms: int = MAX_ATOMS, timeout: int = CONFORMER_TIMEOUT):
        self.max_atoms = max_atoms
        self.timeout = timeout
        self.logger = None
    
    def canonicalize_smiles(self, smiles: str) -> Tuple[Optional[str], str]:
        """
        Canonicalize SMILES string and perform basic sanitization.
        
        Returns:
            (canonical_smiles, qc_flag)
        """
        try:
            # Parse molecule - RDKit should handle stereochemistry backslashes
            mol = Chem.MolFromSmiles(smiles, sanitize=False)
            if mol is None:
                return None, QC_FLAGS["INVALID_SMILES"]
            
            # Try to sanitize
            try:
                Chem.SanitizeMol(mol)
            except:
                # If sanitization fails, try without stereochemistry
                try:
                    Chem.RemoveStereochemistry(mol)
                    Chem.SanitizeMol(mol)
                except:
                    return None, QC_FLAGS["INVALID_SMILES"]
            
            # Check size
            if mol.GetNumAtoms() > self.max_atoms:
                return None, QC_FLAGS["TOO_LARGE"]
            
            # Get canonical SMILES
            canonical_smiles = Chem.MolToSmiles(mol, canonical=True)
            
            return canonical_smiles, QC_FLAGS["OK"]
            
        except Exception as e:
            return None, QC_FLAGS["INVALID_SMILES"]
    
    def generate_3d_conformer(self, smiles: str) -> Tuple[Optional[Chem.Mol], str]:
        """
        Generate 3D conformer with ETKDGv3 -> UFF fallback.
        
        Returns:
            (mol_with_3d, qc_flag)
        """
        try:
            mol = Chem.MolFromSmiles(smiles, sanitize=False)
            if mol is None:
                return None, QC_FLAGS["INVALID_SMILES"]
            
            # Try to sanitize
            try:
                Chem.SanitizeMol(mol)
            except:
                try:
                    Chem.RemoveStereochemistry(mol)
                    Chem.SanitizeMol(mol)
                except:
                    return None, QC_FLAGS["INVALID_SMILES"]
            
            # Add hydrogens
            mol = Chem.AddHs(mol)
            
            # Try ETKDGv3 conformer generation
            try:
                conf_id = AllChem.EmbedMolecule(mol, AllChem.ETKDGv3())
                if conf_id != -1:
                    # ETKDGv3 succeeded, try UFF optimization
                    try:
                        uff_result = UFFOptimizeMolecule(mol, confId=conf_id, maxIters=500)
                        return mol, QC_FLAGS["OK"] if uff_result == 0 else "UFF_PARTIAL"
                    except:
                        # UFF failed but we have a conformer
                        return mol, "NO_OPTIMIZATION"
            except:
                pass
            
            # ETKDGv3 failed, try basic embedding
            try:
                conf_id = AllChem.EmbedMolecule(mol)
                if conf_id != -1:
                    try:
                        uff_result = UFFOptimizeMolecule(mol, confId=conf_id, maxIters=500)
                        return mol, "BASIC_3D" if uff_result == 0 else "BASIC_3D_PARTIAL"
                    except:
                        return mol, "BASIC_3D_NO_OPT"
            except:
                pass
            
            # All 3D methods failed
            return None, QC_FLAGS["FAILED_3D"]
            
        except Exception as e:
            return None, QC_FLAGS["FAILED_3D"]
    
    def mol_to_graph(self, mol: Chem.Mol) -> Data:
        """
        Convert RDKit molecule to PyTorch Geometric graph.
        
        Returns:
            torch_geometric.data.Data object
        """
        # Get conformer
        conf = mol.GetConformer()
        
        # Node features (atoms)
        atom_features = []
        positions = []
        
        for atom in mol.GetAtoms():
            # Atomic number
            atom_features.append(atom.GetAtomicNum())
            
            # 3D coordinates
            pos = conf.GetAtomPosition(atom.GetIdx())
            positions.append([pos.x, pos.y, pos.z])
        
        # Edge features (bonds)
        edge_indices = []
        edge_features = []
        
        for bond in mol.GetBonds():
            i = bond.GetBeginAtomIdx()
            j = bond.GetEndAtomIdx()
            
            # Add both directions
            edge_indices.extend([[i, j], [j, i]])
            
            # Bond features: [bond_type, is_aromatic]
            bond_type = bond.GetBondTypeAsDouble()
            is_aromatic = int(bond.GetIsAromatic())
            bond_feature = [bond_type, is_aromatic]
            
            edge_features.extend([bond_feature, bond_feature])
        
        # Convert to tensors
        z = torch.tensor(atom_features, dtype=torch.long)  # Atomic numbers
        pos = torch.tensor(positions, dtype=torch.float)   # 3D coordinates
        
        if edge_indices:
            edge_index = torch.tensor(edge_indices, dtype=torch.long).t().contiguous()
            edge_attr = torch.tensor(edge_features, dtype=torch.float)
        else:
            # Single atom molecule
            edge_index = torch.empty((2, 0), dtype=torch.long)
            edge_attr = torch.empty((0, 2), dtype=torch.float)
        
        # Create graph
        data = Data(z=z, pos=pos, edge_index=edge_index, edge_attr=edge_attr)
        
        return data
    
    def generate_2d_fingerprint(self, smiles: str) -> Optional[np.ndarray]:
        """
        Generate 2D Morgan fingerprint as fallback.
        
        Returns:
            Morgan fingerprint (2048-bit) or None if failed
        """
        try:
            mol = Chem.MolFromSmiles(smiles, sanitize=False)
            if mol is None:
                return None
            
            try:
                Chem.SanitizeMol(mol)
            except:
                try:
                    Chem.RemoveStereochemistry(mol)
                    Chem.SanitizeMol(mol)
                except:
                    return None
            
            # Generate Morgan fingerprint
            from rdkit.Chem import rdMolDescriptors
            fp = rdMolDescriptors.GetMorganFingerprintAsBitVect(mol, radius=2, nBits=2048)
            return np.array(fp)
            
        except Exception as e:
            return None
    
    def process_smiles(self, smiles: str, failed_log_file: Optional[Path] = None) -> Tuple[Optional[Data], str, Dict]:
        """
        Process single SMILES string to 3D graph with 2D fallback.
        
        Returns:
            (graph_data_or_fingerprint, qc_flag, metadata)
        """
        metadata = {
            "original_smiles": smiles,
            "canonical_smiles": None,
            "num_atoms": 0,
            "num_bonds": 0,
            "molecular_weight": 0.0,
            "representation_type": "3D_GRAPH"
        }
        
        # Canonicalize SMILES
        canonical_smiles, qc_flag = self.canonicalize_smiles(smiles)
        if canonical_smiles is None:
            return None, qc_flag, metadata
        
        metadata["canonical_smiles"] = canonical_smiles
        
        # Try 3D conformer generation
        mol_3d, conf_qc_flag = self.generate_3d_conformer(canonical_smiles)
        
        if mol_3d is not None:
            # 3D conformer succeeded
            if conf_qc_flag != QC_FLAGS["OK"]:
                qc_flag = conf_qc_flag
            
            # Extract metadata
            metadata["num_atoms"] = mol_3d.GetNumAtoms()
            metadata["num_bonds"] = mol_3d.GetNumBonds()
            metadata["molecular_weight"] = Descriptors.MolWt(mol_3d)
            
            # Convert to graph
            try:
                graph_data = self.mol_to_graph(mol_3d)
                return graph_data, qc_flag, metadata
            except Exception as e:
                # Graph conversion failed, try 2D fallback
                pass
        
        # 3D failed, try 2D fingerprint fallback
        fingerprint = self.generate_2d_fingerprint(canonical_smiles)
        if fingerprint is not None:
            # Log failed conformer
            if failed_log_file:
                try:
                    with open(failed_log_file, 'a', encoding='utf-8') as f:
                        f.write(f"{canonical_smiles}\n")
                except:
                    pass
            
            # Get basic molecular properties
            try:
                mol = Chem.MolFromSmiles(canonical_smiles)
                if mol is not None:
                    metadata["num_atoms"] = mol.GetNumAtoms()
                    metadata["num_bonds"] = mol.GetNumBonds()
                    metadata["molecular_weight"] = Descriptors.MolWt(mol)
            except:
                pass
            
            metadata["representation_type"] = "2D_FINGERPRINT"
            
            # Create a simple data structure for 2D fingerprint
            fingerprint_data = {
                'fingerprint': fingerprint,
                'smiles': canonical_smiles,
                'type': '2D_MORGAN'
            }
            
            return fingerprint_data, "2D_FALLBACK", metadata
        
        # Both 3D and 2D failed
        return None, conf_qc_flag, metadata

def process_single_smiles(args):
    """Worker function for multiprocessing."""
    smiles_hash, smiles, cache_dir, max_atoms, timeout, failed_log_file = args
    
    cache_file = Path(cache_dir) / f"{smiles_hash}.pt"
    
    # Check cache
    if cache_file.exists():
        return smiles_hash, str(cache_file), QC_FLAGS["OK"], {}
    
    # Process SMILES
    extractor = MolecularGraphExtractor(max_atoms, timeout)
    data, qc_flag, metadata = extractor.process_smiles(smiles, failed_log_file)
    
    if data is not None:
        # Save to cache (both 3D graphs and 2D fingerprints)
        torch.save({
            'data': data,
            'metadata': metadata,
            'smiles': smiles,
            'qc_flag': qc_flag
        }, cache_file)
        
        return smiles_hash, str(cache_file), qc_flag, metadata
    else:
        return smiles_hash, None, qc_flag, metadata

def process_tsv_files(tsv_files: List[Path], output_dir: Path, logger: logging.Logger) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Process all TSV files to extract unique SMILES and create pair index.
    
    Returns:
        (ligand_manifest, pair_index_lig)
    """
    logger.info(f"Processing {len(tsv_files)} TSV files for ligands")
    
    unique_smiles = {}  # smiles_hash -> canonical_smiles
    pair_records = []
    qc_stats = defaultdict(int)
    
    for tsv_file in tsv_files:
        logger.info(f"Processing: {tsv_file}")
        
        try:
            df = parse_tsv_robust(tsv_file)
            logger.info(f"Loaded {len(df)} records from {tsv_file}")
            
            if REQUIRED_LIGAND_COLUMN not in df.columns:
                logger.error(f"Missing required column '{REQUIRED_LIGAND_COLUMN}' in {tsv_file}")
                continue
            
            for idx, row in df.iterrows():
                smiles = row.get(REQUIRED_LIGAND_COLUMN, "")
                
                if pd.isna(smiles) or not smiles.strip():
                    qc_stats["missing_smiles"] += 1
                    pair_records.append({
                        "source_file": tsv_file.name,
                        "row_index": idx,
                        "smiles_hash": None,
                        "qc_flag": "MISSING_SMILES"
                    })
                    continue
                
                smiles = str(smiles).strip()
                
                # Quick canonicalization check
                extractor = MolecularGraphExtractor()
                canonical_smiles, qc_flag = extractor.canonicalize_smiles(smiles)
                
                # Debug: print first few SMILES that fail
                if canonical_smiles is None and qc_stats["INVALID_SMILES"] < 5:
                    logger.warning(f"Failed to parse SMILES: '{smiles}' -> {qc_flag}")
                
                if canonical_smiles is None:
                    qc_stats[qc_flag] += 1
                    pair_records.append({
                        "source_file": tsv_file.name,
                        "row_index": idx,
                        "smiles_hash": None,
                        "qc_flag": qc_flag
                    })
                    continue
                
                # Compute SMILES hash
                smiles_hash = compute_smiles_hash(canonical_smiles)
                
                # Store unique SMILES
                if smiles_hash not in unique_smiles:
                    unique_smiles[smiles_hash] = canonical_smiles
                    qc_stats["unique_smiles"] += 1
                
                # Record pair mapping
                pair_records.append({
                    "source_file": tsv_file.name,
                    "row_index": idx,
                    "smiles_hash": smiles_hash,
                    "qc_flag": qc_flag
                })
                
                qc_stats["total_processed"] += 1
        
        except Exception as e:
            logger.error(f"Failed to process {tsv_file}: {e}")
            continue
    
    logger.info(f"QC Statistics: {dict(qc_stats)}")
    
    # Create ligand manifest
    ligand_records = []
    for smiles_hash, canonical_smiles in unique_smiles.items():
        ligand_records.append({
            "smiles_hash": smiles_hash,
            "canonical_smiles": canonical_smiles,
            "graph_path": None,  # Will be filled after processing
            "num_atoms": None,
            "num_bonds": None,
            "molecular_weight": None
        })
    
    ligand_manifest = pd.DataFrame(ligand_records)
    pair_index_lig = pd.DataFrame(pair_records)
    
    # Save QC report
    save_qc_report(output_dir, dict(qc_stats), "Stage2_Ligand_Extraction")
    
    return ligand_manifest, pair_index_lig

def main():
    parser = argparse.ArgumentParser(description="Stage 2: Ligand Feature Extraction")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR,
                       help="Directory containing TSV files")
    parser.add_argument("--output-dir", type=Path, default=LIGAND_OUTPUT_DIR,
                       help="Output directory")
    parser.add_argument("--max-atoms", type=int, default=MAX_ATOMS,
                       help="Maximum number of atoms per molecule")
    parser.add_argument("--timeout", type=int, default=CONFORMER_TIMEOUT,
                       help="Timeout for conformer generation")
    parser.add_argument("--n-workers", type=int, default=mp.cpu_count()//2,
                       help="Number of parallel workers")
    
    args = parser.parse_args()
    
    # Set up
    set_random_seeds()
    create_output_directories()
    
    # Set up logging
    log_file = args.output_dir / "run_log.txt"
    logger = setup_logging(log_file)
    
    logger.info("=== Stage 2: Ligand Feature Extraction ===")
    logger.info(f"Data directory: {args.data_dir}")
    logger.info(f"Output directory: {args.output_dir}")
    logger.info(f"Max atoms: {args.max_atoms}")
    logger.info(f"Workers: {args.n_workers}")
    
    # Find TSV files
    tsv_files = list(args.data_dir.glob("*.tsv"))
    if not tsv_files:
        logger.error(f"No TSV files found in {args.data_dir}")
        return
    
    logger.info(f"Found {len(tsv_files)} TSV files: {[f.name for f in tsv_files]}")
    
    # Process TSV files
    start_time = time.time()
    ligand_manifest, pair_index_lig = process_tsv_files(tsv_files, args.output_dir, logger)
    
    logger.info(f"Found {len(ligand_manifest)} unique SMILES")
    logger.info(f"Created {len(pair_index_lig)} pair mappings")
    
    # Process SMILES to 3D graphs with 2D fallback
    logger.info("Generating molecular representations (3D graphs with 2D fallback)...")
    
    # Create failed conformers log file
    failed_log_file = args.output_dir / "failed_conformers.txt"
    
    # Prepare arguments for multiprocessing
    process_args = []
    for _, row in ligand_manifest.iterrows():
        process_args.append((
            row['smiles_hash'],
            row['canonical_smiles'],
            LIGAND_CACHE_DIR,
            args.max_atoms,
            args.timeout,
            failed_log_file
        ))
    
    # Process in parallel
    results = []
    if args.n_workers > 1:
        with mp.Pool(args.n_workers) as pool:
            results = list(tqdm(
                pool.imap(process_single_smiles, process_args),
                total=len(process_args),
                desc="Processing SMILES"
            ))
    else:
        results = [process_single_smiles(arg) for arg in tqdm(process_args, desc="Processing SMILES")]
    
    # Update ligand manifest
    graph_paths = {}
    metadata_dict = {}
    qc_flags = {}
    
    for smiles_hash, graph_path, qc_flag, metadata in results:
        graph_paths[smiles_hash] = graph_path
        metadata_dict[smiles_hash] = metadata
        qc_flags[smiles_hash] = qc_flag
    
    ligand_manifest['graph_path'] = ligand_manifest['smiles_hash'].map(graph_paths)
    ligand_manifest['qc_flag'] = ligand_manifest['smiles_hash'].map(qc_flags)
    
    # Add metadata
    for col in ['num_atoms', 'num_bonds', 'molecular_weight']:
        ligand_manifest[col] = ligand_manifest['smiles_hash'].apply(
            lambda x: metadata_dict.get(x, {}).get(col, None)
        )
    
    # Add representation type
    ligand_manifest['representation_type'] = ligand_manifest['smiles_hash'].apply(
        lambda x: metadata_dict.get(x, {}).get('representation_type', 'UNKNOWN')
    )
    
    # Handle empty ligand manifest
    if len(ligand_manifest) == 0:
        logger.error("No valid ligands found. Creating empty outputs.")
        ligand_manifest = pd.DataFrame(columns=['smiles_hash', 'canonical_smiles', 'graph_path', 'qc_flag', 'num_atoms', 'num_bonds', 'molecular_weight'])
    else:
        # Remove failed molecules
        valid_mask = ligand_manifest['graph_path'].notna()
        ligand_manifest = ligand_manifest[valid_mask]
    
    logger.info(f"Successfully processed {len(ligand_manifest)} molecules")
    
    # Log representation type statistics
    if len(ligand_manifest) > 0:
        rep_stats = ligand_manifest['representation_type'].value_counts()
        logger.info("Representation type statistics:")
        for rep_type, count in rep_stats.items():
            logger.info(f"  {rep_type}: {count}")
        
        # Log QC flag statistics
        qc_stats = ligand_manifest['qc_flag'].value_counts()
        logger.info("QC flag statistics:")
        for qc_flag, count in qc_stats.items():
            logger.info(f"  {qc_flag}: {count}")
        
        # Check if failed conformers log exists
        failed_log_file = args.output_dir / "failed_conformers.txt"
        if failed_log_file.exists():
            with open(failed_log_file, 'r') as f:
                failed_count = len(f.readlines())
            logger.info(f"Failed conformers logged: {failed_count} (see {failed_log_file})")
    
    # Save outputs
    ligand_manifest_path = args.output_dir / "ligand_manifest.parquet"
    pair_index_lig_path = args.output_dir / "pair_index_lig.parquet"
    
    ligand_manifest.to_parquet(ligand_manifest_path, index=False)
    pair_index_lig.to_parquet(pair_index_lig_path, index=False)
    
    logger.info(f"Saved ligand manifest: {ligand_manifest_path}")
    logger.info(f"Saved pair index: {pair_index_lig_path}")
    
    # Summary
    end_time = time.time()
    runtime = end_time - start_time
    
    logger.info(f"=== Stage 2 Complete ===")
    logger.info(f"Runtime: {runtime:.2f} seconds")
    logger.info(f"Unique molecules: {len(ligand_manifest)}")
    logger.info(f"Cache directory: {LIGAND_CACHE_DIR}")

if __name__ == "__main__":
    main()
