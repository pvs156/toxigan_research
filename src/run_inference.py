#!/usr/bin/env python3
"""
Stage 5: Evaluation & Inference

Predict NSAID binding affinities using the trained GNN model.
"""
import os
import sys
import json
import time
import argparse
import hashlib
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any

import pandas as pd
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torch_geometric.data import Batch
from tqdm import tqdm

# Add src to path
sys.path.append(str(Path(__file__).parent))
from config import *
from utils_common import *
from simple_model import SimpleBindingModel
from run_training import ImprovedBindingModel, create_simple_model
from run_step1 import ProteinFeatureExtractor
from run_step2 import MolecularGraphExtractor

class NSAIDInferenceDataset:
    """Dataset for NSAID inference."""
    
    def __init__(self, samples_df: pd.DataFrame, protein_manifest: pd.DataFrame, 
                 ligand_manifest: pd.DataFrame):
        self.samples_df = samples_df.reset_index(drop=True)
        self.protein_manifest = protein_manifest.set_index('seq_hash')
        self.ligand_manifest = ligand_manifest.set_index('smiles_hash')
        
    def __len__(self):
        return len(self.samples_df)
    
    def __getitem__(self, idx):
        sample = self.samples_df.iloc[idx]
        
        # Load protein embedding
        seq_hash = sample['seq_hash']
        if seq_hash not in self.protein_manifest.index:
            raise KeyError(f"Protein sequence hash {seq_hash} not found in manifest")
        
        protein_path = self.protein_manifest.loc[seq_hash, 'embedding_path']
        protein_data = np.load(protein_path)
        protein_vector = torch.tensor(protein_data['embedding'], dtype=torch.float)
        
        # Load ligand graph or fingerprint
        smiles_hash = sample['smiles_hash']
        if smiles_hash not in self.ligand_manifest.index:
            raise KeyError(f"SMILES hash {smiles_hash} not found in manifest")
        
        graph_path = self.ligand_manifest.loc[smiles_hash, 'graph_path']
        ligand_data = torch.load(graph_path, weights_only=False)
        
        # Handle both 3D graphs and 2D fingerprints
        if isinstance(ligand_data['data'], dict) and 'fingerprint' in ligand_data['data']:
            # 2D fingerprint fallback - convert to simple graph representation
            fingerprint = torch.tensor(ligand_data['data']['fingerprint'], dtype=torch.float)
            # Create a dummy graph with fingerprint as node features
            from torch_geometric.data import Data
            ligand_graph = Data(
                x=fingerprint.unsqueeze(0),  # Single node with fingerprint features
                edge_index=torch.empty((2, 0), dtype=torch.long),  # No edges
                z=torch.tensor([6], dtype=torch.long),  # Dummy atomic number
                pos=torch.zeros((1, 3), dtype=torch.float),  # Dummy position
                batch=torch.tensor([0], dtype=torch.long)  # Single graph
            )
            representation_type = "2D_FINGERPRINT"
        else:
            # 3D graph
            ligand_graph = ligand_data['data']
            representation_type = "3D_GRAPH"
        
        return {
            'ligand_graph': ligand_graph,
            'protein_vector': protein_vector,
            'drug_name': sample.get('drug_name', 'Unknown'),
            'target_name': sample.get('target_name', 'Unknown'),
            'representation_type': representation_type,
            'smiles': sample.get('smiles', ''),
            'sequence': sample.get('sequence', '')
        }

def collate_inference_batch(batch):
    """Custom collate function for inference batches."""
    ligand_graphs = [item['ligand_graph'] for item in batch]
    protein_vectors = torch.stack([item['protein_vector'] for item in batch])
    
    # Batch the graphs
    ligand_batch = Batch.from_data_list(ligand_graphs)
    
    # Collect metadata
    drug_names = [item['drug_name'] for item in batch]
    target_names = [item['target_name'] for item in batch]
    representation_types = [item['representation_type'] for item in batch]
    smiles_list = [item['smiles'] for item in batch]
    sequences = [item['sequence'] for item in batch]
    
    return {
        'ligand_batch': ligand_batch,
        'protein_vectors': protein_vectors,
        'drug_names': drug_names,
        'target_names': target_names,
        'representation_types': representation_types,
        'smiles': smiles_list,
        'sequences': sequences
    }

def process_nsaid_data(nsaid_files: List[Path], protein_manifest: pd.DataFrame, 
                      ligand_manifest: pd.DataFrame, logger) -> pd.DataFrame:
    """Process NSAID TSV files and create inference samples."""
    
    all_samples = []
    
    for nsaid_file in nsaid_files:
        logger.info(f"Processing NSAID file: {nsaid_file.name}")
        
        try:
            # Read TSV with robust parsing
            df = pd.read_csv(nsaid_file, sep='\t', low_memory=False, encoding='utf-8')
            logger.info(f"Loaded {len(df)} records from {nsaid_file.name}")
            
            # Extract required columns
            required_cols = ['Ligand SMILES', 'BindingDB Ligand Name', 'Target Name']
            
            # Check for sequence column variations
            seq_col = None
            for col in df.columns:
                if 'Target Chain Sequence' in col or 'BindingDB Target Chain Sequence' in col:
                    seq_col = col
                    break
            
            if seq_col is None:
                logger.warning(f"No target sequence column found in {nsaid_file.name}")
                continue
            
            required_cols.append(seq_col)
            
            # Filter for rows with required data
            valid_mask = df[required_cols].notna().all(axis=1)
            df_valid = df[valid_mask].copy()
            
            logger.info(f"Found {len(df_valid)} valid records with all required fields")
            
            if len(df_valid) == 0:
                continue
            
            # Process each record
            for _, row in df_valid.iterrows():
                smiles = str(row['Ligand SMILES']).strip()
                sequence = str(row[seq_col]).strip()
                drug_name = str(row['BindingDB Ligand Name']).strip()
                target_name = str(row['Target Name']).strip()
                
                if not smiles or not sequence or smiles == 'nan' or sequence == 'nan':
                    continue
                
                # Generate hashes
                smiles_hash = hashlib.sha1(smiles.encode()).hexdigest()
                seq_hash = hashlib.sha1(sequence.encode()).hexdigest()
                
                # Check if we have cached features
                has_protein = seq_hash in protein_manifest.index
                has_ligand = smiles_hash in ligand_manifest.index
                
                if has_protein and has_ligand:
                    all_samples.append({
                        'smiles': smiles,
                        'sequence': sequence,
                        'smiles_hash': smiles_hash,
                        'seq_hash': seq_hash,
                        'drug_name': drug_name,
                        'target_name': target_name,
                        'source_file': nsaid_file.name
                    })
                else:
                    if not has_protein:
                        logger.debug(f"Missing protein features for {target_name}")
                    if not has_ligand:
                        logger.debug(f"Missing ligand features for {drug_name}")
        
        except Exception as e:
            logger.error(f"Error processing {nsaid_file.name}: {e}")
            continue
    
    if not all_samples:
        logger.error("No valid samples found with cached features!")
        return pd.DataFrame()
    
    samples_df = pd.DataFrame(all_samples)
    logger.info(f"Created {len(samples_df)} inference samples from {len(nsaid_files)} NSAID files")
    
    # Log statistics
    logger.info(f"Unique drugs: {samples_df['drug_name'].nunique()}")
    logger.info(f"Unique targets: {samples_df['target_name'].nunique()}")
    logger.info(f"Source files: {samples_df['source_file'].nunique()}")
    
    return samples_df

def run_inference(model: nn.Module, dataset: NSAIDInferenceDataset, 
                 batch_size: int, device: str, logger) -> pd.DataFrame:
    """Run inference on NSAID dataset."""
    
    dataloader = DataLoader(
        dataset, 
        batch_size=batch_size, 
        shuffle=False, 
        collate_fn=collate_inference_batch,
        num_workers=0
    )
    
    model.eval()
    all_predictions = []
    
    logger.info(f"Running inference on {len(dataset)} samples...")
    
    with torch.no_grad():
        for batch in tqdm(dataloader, desc="Inference"):
            # Move to device
            ligand_batch = batch['ligand_batch'].to(device)
            protein_vectors = batch['protein_vectors'].to(device)
            
            # Forward pass
            predictions = model(ligand_batch, protein_vectors)
            predictions_cpu = predictions.cpu().numpy()
            
            # Collect results
            for i in range(len(predictions_cpu)):
                all_predictions.append({
                    'Drug': batch['drug_names'][i],
                    'Target': batch['target_names'][i],
                    'Predicted_pAff': float(predictions_cpu[i]),
                    'Representation_Type': batch['representation_types'][i],
                    'SMILES': batch['smiles'][i],
                    'Sequence': batch['sequences'][i]
                })
    
    results_df = pd.DataFrame(all_predictions)
    logger.info(f"Generated {len(results_df)} predictions")
    
    return results_df

def create_summary_report(predictions_df: pd.DataFrame, runtime: float) -> Dict[str, Any]:
    """Create summary report of inference results."""
    
    if len(predictions_df) == 0:
        return {
            "total_predictions": 0,
            "error": "No predictions generated"
        }
    
    # Basic statistics
    pAff_values = predictions_df['Predicted_pAff'].values
    
    summary = {
        "total_predictions": len(predictions_df),
        "unique_drugs": predictions_df['Drug'].nunique(),
        "unique_targets": predictions_df['Target'].nunique(),
        "runtime_seconds": runtime,
        "pAff_statistics": {
            "mean": float(np.mean(pAff_values)),
            "std": float(np.std(pAff_values)),
            "min": float(np.min(pAff_values)),
            "max": float(np.max(pAff_values)),
            "median": float(np.median(pAff_values))
        },
        "representation_distribution": predictions_df['Representation_Type'].value_counts().to_dict(),
        "top_predictions": predictions_df.nlargest(10, 'Predicted_pAff')[['Drug', 'Target', 'Predicted_pAff']].to_dict('records'),
        "drug_statistics": predictions_df.groupby('Drug')['Predicted_pAff'].agg(['count', 'mean', 'std']).to_dict('index'),
        "target_statistics": predictions_df.groupby('Target')['Predicted_pAff'].agg(['count', 'mean', 'std']).to_dict('index')
    }
    
    return summary

def main():
    parser = argparse.ArgumentParser(description="Stage 5: NSAID Inference")
    parser.add_argument("--model-path", type=Path, required=True,
                       help="Path to trained model checkpoint")
    parser.add_argument("--nsaid-dir", type=Path, 
                       default=Path("C:/Users/Asus/Downloads/Bindingdb_NSAID"),
                       help="Directory containing NSAID TSV files")
    parser.add_argument("--protein-dir", type=Path, default=PROTEIN_OUTPUT_DIR,
                       help="Protein features directory")
    parser.add_argument("--ligand-dir", type=Path, default=LIGAND_OUTPUT_DIR,
                       help="Ligand features directory")
    parser.add_argument("--output-dir", type=Path, default=Path("outputs/inference_nsaid"),
                       help="Output directory")
    parser.add_argument("--batch-size", type=int, default=16,
                       help="Batch size for inference")
    parser.add_argument("--device", type=str, default="auto",
                       help="Device for inference")
    parser.add_argument("--seed", type=int, default=RANDOM_SEED,
                       help="Random seed")
    
    args = parser.parse_args()
    
    # Set random seed
    set_random_seeds()
    
    # Setup device
    if args.device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    else:
        device = args.device
    
    # Create output directory
    args.output_dir.mkdir(parents=True, exist_ok=True)
    
    # Setup logging
    log_file = args.output_dir / "run_log.txt"
    logger = setup_logging(log_file)
    
    start_time = time.time()
    
    logger.info("=== Stage 5: NSAID Inference ===")
    logger.info(f"Model path: {args.model_path}")
    logger.info(f"NSAID directory: {args.nsaid_dir}")
    logger.info(f"Protein directory: {args.protein_dir}")
    logger.info(f"Ligand directory: {args.ligand_dir}")
    logger.info(f"Output directory: {args.output_dir}")
    logger.info(f"Batch size: {args.batch_size}")
    logger.info(f"Device: {device}")
    logger.info(f"Random seed: {args.seed}")
    
    try:
        # Load cached manifests
        logger.info("Loading cached protein and ligand manifests...")
        protein_manifest = pd.read_parquet(args.protein_dir / "protein_manifest.parquet")
        ligand_manifest = pd.read_parquet(args.ligand_dir / "ligand_manifest.parquet")
        
        logger.info(f"Loaded {len(protein_manifest)} cached proteins")
        logger.info(f"Loaded {len(ligand_manifest)} cached ligands")
        
        # Set index for fast lookup
        protein_manifest = protein_manifest.set_index('seq_hash')
        ligand_manifest = ligand_manifest.set_index('smiles_hash')
        
        # Find NSAID files
        nsaid_files = list(args.nsaid_dir.glob("*.tsv"))
        if not nsaid_files:
            raise FileNotFoundError(f"No TSV files found in {args.nsaid_dir}")
        
        logger.info(f"Found {len(nsaid_files)} NSAID files")
        
        # Process NSAID data
        samples_df = process_nsaid_data(nsaid_files, protein_manifest, ligand_manifest, logger)
        
        if len(samples_df) == 0:
            raise ValueError("No valid samples found for inference")
        
        # Load trained model
        logger.info(f"Loading trained model from {args.model_path}")
        
        if not args.model_path.exists():
            raise FileNotFoundError(f"Model file not found: {args.model_path}")
        
        # Load checkpoint to determine model type
        checkpoint = torch.load(args.model_path, map_location=device, weights_only=False)
        
        # Create appropriate model architecture
        if 'config' in checkpoint and checkpoint['config'].get('model_type') == 'ImprovedBindingModel':
            logger.info("Loading ImprovedBindingModel")
            model = ImprovedBindingModel(
                protein_dim=ESM2_EMBEDDING_DIM,
                ligand_hidden=64,
                protein_hidden=128,
                fusion_hidden=128,
                dropout=0.2
            ).to(device)
        else:
            logger.info("Loading SimpleBindingModel")
            model = create_simple_model(protein_dim=ESM2_EMBEDDING_DIM, device=device)
        
        if 'model_state_dict' in checkpoint:
            model.load_state_dict(checkpoint['model_state_dict'])
            logger.info("Loaded model state dict from checkpoint")
        else:
            model.load_state_dict(checkpoint)
            logger.info("Loaded model weights directly")
        
        model.eval()
        logger.info("Model loaded successfully")
        
        # Create inference dataset
        dataset = NSAIDInferenceDataset(samples_df, protein_manifest, ligand_manifest)
        
        # Run inference
        predictions_df = run_inference(model, dataset, args.batch_size, device, logger)
        
        # Save predictions
        predictions_file = args.output_dir / "predictions.csv"
        predictions_df.to_csv(predictions_file, index=False)
        logger.info(f"Saved predictions to {predictions_file}")
        
        # Create and save summary report
        end_time = time.time()
        runtime = end_time - start_time
        
        summary_report = create_summary_report(predictions_df, runtime)
        
        summary_file = args.output_dir / "summary_report.json"
        with open(summary_file, 'w') as f:
            json.dump(summary_report, f, indent=2)
        logger.info(f"Saved summary report to {summary_file}")
        
        # Log key results
        logger.info("=== Inference Results ===")
        logger.info(f"Total predictions: {summary_report['total_predictions']}")
        logger.info(f"Unique drugs: {summary_report['unique_drugs']}")
        logger.info(f"Unique targets: {summary_report['unique_targets']}")
        logger.info(f"Mean predicted pAff: {summary_report['pAff_statistics']['mean']:.2f}")
        logger.info(f"pAff range: {summary_report['pAff_statistics']['min']:.2f} - {summary_report['pAff_statistics']['max']:.2f}")
        
        rep_dist = summary_report['representation_distribution']
        for rep_type, count in rep_dist.items():
            logger.info(f"  {rep_type}: {count}")
        
        logger.info("=== Top 5 Predictions ===")
        for i, pred in enumerate(summary_report['top_predictions'][:5], 1):
            logger.info(f"{i}. {pred['Drug']} -> {pred['Target']}: pAff = {pred['Predicted_pAff']:.2f}")
        
        logger.info("=== Stage 5 Complete ===")
        logger.info(f"Runtime: {runtime:.2f} seconds")
        
    except Exception as e:
        logger.error(f"Inference failed: {e}")
        raise

if __name__ == "__main__":
    main()
