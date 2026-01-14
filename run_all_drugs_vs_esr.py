#!/usr/bin/env python3
"""
Generate predictions for all drugs vs ESR1 and ESR2 receptors.
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import torch
import torch.nn as nn
from torch_geometric.data import Batch

sys.path.append(str(Path(__file__).parent / "src"))
from config import *
from utils_common import *
from run_step1 import ProteinFeatureExtractor
from run_step2 import MolecularGraphExtractor
from run_step5 import NSAID_DRUGS, TARGET_RECEPTORS
from run_training import ImprovedBindingModel
from simple_model import SimpleBindingModel, create_simple_model

def run_all_drugs_vs_esr(model: nn.Module, output_dir: Path, device: str, logger):
    """Run predictions for all drugs vs ESR1 and ESR2 receptors."""
    
    logger.info("=" * 70)
    logger.info("Generating All Drugs vs ESR1/ESR2 Predictions")
    logger.info("=" * 70)
    
    # Initialize extractors
    protein_extractor = ProteinFeatureExtractor(device=device)
    protein_extractor.logger = logger
    ligand_extractor = MolecularGraphExtractor()
    
    predictions = []
    
    # Get ESR1 and ESR2 sequences
    esr1_sequence = TARGET_RECEPTORS["ESR1"]
    esr2_sequence = TARGET_RECEPTORS["ESR2"]
    
    # Compute embeddings for ESR1 and ESR2
    logger.info("Computing protein embeddings for ESR1 and ESR2...")
    esr1_hash = compute_sequence_hash(esr1_sequence, ESM2_MODEL_NAME)
    esr2_hash = compute_sequence_hash(esr2_sequence, ESM2_MODEL_NAME)
    
    # Check if we have cached embeddings
    protein_manifest_path = PROTEIN_OUTPUT_DIR / "protein_manifest.parquet"
    if protein_manifest_path.exists():
        protein_manifest = pd.read_parquet(protein_manifest_path)
        if esr1_hash in protein_manifest['seq_hash'].values:
            esr1_embedding_path = protein_manifest[protein_manifest['seq_hash'] == esr1_hash]['embedding_path'].iloc[0]
            esr1_embedding = np.load(esr1_embedding_path)['embedding']
            logger.info("  Using cached ESR1 embedding")
        else:
            esr1_embedding = protein_extractor.extract_embedding(esr1_sequence)
            logger.info("  Computed new ESR1 embedding")
        
        if esr2_hash in protein_manifest['seq_hash'].values:
            esr2_embedding_path = protein_manifest[protein_manifest['seq_hash'] == esr2_hash]['embedding_path'].iloc[0]
            esr2_embedding = np.load(esr2_embedding_path)['embedding']
            logger.info("  Using cached ESR2 embedding")
        else:
            esr2_embedding = protein_extractor.extract_embedding(esr2_sequence)
            logger.info("  Computed new ESR2 embedding")
    else:
        esr1_embedding = protein_extractor.extract_embedding(esr1_sequence)
        esr2_embedding = protein_extractor.extract_embedding(esr2_sequence)
        logger.info("  Computed new embeddings for ESR1 and ESR2")
    
    # Process each drug
    for drug_name, smiles in NSAID_DRUGS.items():
        logger.info(f"Processing {drug_name}: {smiles}")
        
        # Process SMILES to graph
        graph_data, qc_flag, metadata = ligand_extractor.process_smiles(smiles)
        if graph_data is None:
            logger.warning(f"Failed to process {drug_name}: {qc_flag}")
            continue
        
        # Predict vs ESR1
        try:
            protein_tensor = torch.tensor(esr1_embedding, dtype=torch.float).unsqueeze(0).to(device)
            ligand_batch = Batch.from_data_list([graph_data]).to(device)
            
            model.eval()
            with torch.no_grad():
                pred_pAff = model(ligand_batch, protein_tensor).cpu().item()
            
            pred_affinity_nM = (10 ** (-pred_pAff)) * 1e9
            
            predictions.append({
                'Drug': drug_name,
                'Receptor': 'ESR1',
                'Predicted_pAff': pred_pAff,
                'Predicted_Ki_nM': pred_affinity_nM,
                'SMILES': smiles,
                'Representation_Type': metadata.get('representation_type', '3D_GRAPH')
            })
            
            logger.info(f"  ESR1: pAff={pred_pAff:.3f}, Ki={pred_affinity_nM:.2f} nM")
        except Exception as e:
            logger.error(f"  Error predicting {drug_name} vs ESR1: {e}")
        
        # Predict vs ESR2
        try:
            protein_tensor = torch.tensor(esr2_embedding, dtype=torch.float).unsqueeze(0).to(device)
            ligand_batch = Batch.from_data_list([graph_data]).to(device)
            
            model.eval()
            with torch.no_grad():
                pred_pAff = model(ligand_batch, protein_tensor).cpu().item()
            
            pred_affinity_nM = (10 ** (-pred_pAff)) * 1e9
            
            predictions.append({
                'Drug': drug_name,
                'Receptor': 'ESR2',
                'Predicted_pAff': pred_pAff,
                'Predicted_Ki_nM': pred_affinity_nM,
                'SMILES': smiles,
                'Representation_Type': metadata.get('representation_type', '3D_GRAPH')
            })
            
            logger.info(f"  ESR2: pAff={pred_pAff:.3f}, Ki={pred_affinity_nM:.2f} nM")
        except Exception as e:
            logger.error(f"  Error predicting {drug_name} vs ESR2: {e}")
    
    # Save predictions
    results_df = pd.DataFrame(predictions)
    output_file = output_dir / "all_drugs_vs_esr_predictions.csv"
    results_df.to_csv(output_file, index=False)
    
    logger.info(f"Generated {len(predictions)} predictions")
    logger.info(f"Results saved to: {output_file}")
    
    return results_df

def main():
    output_dir = Path("outputs/all_drugs_vs_esr")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    log_file = output_dir / "log.txt"
    logger = setup_logging(log_file)
    
    device = "cuda" if torch.cuda.is_available() else "cpu"
    logger.info(f"Using device: {device}")
    
    # Load model
    model_paths = [
        Path("models/hormonet_real.pt"),
        Path("models/hormonet_multiview.pt"),
        Path("models/hormonet_baseline.pt")
    ]
    
    model_path = None
    for path in model_paths:
        if path.exists():
            model_path = path
            break
    
    if model_path is None:
        logger.error("Model file not found.")
        return
    
    logger.info(f"Loading model from: {model_path}")
    checkpoint = torch.load(model_path, map_location=device, weights_only=False)
    
    checkpoint_keys = list(checkpoint.keys()) if isinstance(checkpoint, dict) else []
    
    if any('network' in str(k) for k in checkpoint_keys):
        model = create_simple_model(protein_dim=ESM2_EMBEDDING_DIM, device=device)
        try:
            if 'model_state_dict' in checkpoint:
                model.load_state_dict(checkpoint['model_state_dict'], strict=False)
            elif 'state_dict' in checkpoint:
                model.load_state_dict(checkpoint['state_dict'], strict=False)
            else:
                model.load_state_dict(checkpoint, strict=False)
        except:
            pass
    elif 'config' in checkpoint and checkpoint['config'].get('model_type') == 'ImprovedBindingModel':
        model = ImprovedBindingModel(
            protein_dim=ESM2_EMBEDDING_DIM,
            ligand_hidden=64,
            protein_hidden=128,
            fusion_hidden=128,
            dropout=0.2
        ).to(device)
        if 'model_state_dict' in checkpoint:
            model.load_state_dict(checkpoint['model_state_dict'])
        elif 'state_dict' in checkpoint:
            model.load_state_dict(checkpoint['state_dict'])
        else:
            model.load_state_dict(checkpoint)
    else:
        model = create_simple_model(protein_dim=ESM2_EMBEDDING_DIM, device=device)
        if 'model_state_dict' in checkpoint:
            model.load_state_dict(checkpoint['model_state_dict'])
        elif 'state_dict' in checkpoint:
            model.load_state_dict(checkpoint['state_dict'])
        else:
            try:
                model.load_state_dict(checkpoint)
            except:
                pass
    
    model.eval()
    
    # Run predictions
    run_all_drugs_vs_esr(model, output_dir, device, logger)

if __name__ == "__main__":
    main()








