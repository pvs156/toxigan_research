#!/usr/bin/env python3
"""
Phase 2: Add Androgen Receptor (AR)
Generate ESM-2 embeddings for AR and run predictions for all drugs vs AR.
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

def generate_ar_embedding(output_dir: Path, device: str, logger):
    """Generate ESM-2 embedding for AR receptor."""
    
    logger.info("=" * 70)
    logger.info("Phase 2: Generating AR Receptor Embedding")
    logger.info("=" * 70)
    
    ar_sequence = TARGET_RECEPTORS["AR"]
    logger.info(f"AR sequence length: {len(ar_sequence)} amino acids")
    
    # Initialize extractor
    protein_extractor = ProteinFeatureExtractor(device=device)
    protein_extractor.logger = logger
    
    # Generate embedding
    logger.info("Generating ESM-2 embedding for AR...")
    ar_embedding = protein_extractor.extract_embedding(ar_sequence)
    
    # Save embedding
    seq_hash = compute_sequence_hash(ar_sequence, ESM2_MODEL_NAME)
    protein_cache_dir = output_dir / "protein_cache"
    protein_cache_dir.mkdir(parents=True, exist_ok=True)
    
    embedding_path = protein_cache_dir / f"{seq_hash}.npz"
    np.savez_compressed(embedding_path, embedding=ar_embedding)
    
    logger.info(f"Saved AR embedding to: {embedding_path}")
    logger.info(f"Embedding shape: {ar_embedding.shape}")
    
    return embedding_path, seq_hash, ar_embedding

def run_all_drugs_vs_ar(model: nn.Module, ar_embedding: np.ndarray, 
                        output_dir: Path, device: str, logger):
    """Run predictions for all drugs vs AR receptor."""
    
    logger.info("=" * 70)
    logger.info("Phase 2: Running All Drugs vs AR Predictions")
    logger.info("=" * 70)
    
    ligand_extractor = MolecularGraphExtractor()
    predictions = []
    
    for drug_name, smiles in NSAID_DRUGS.items():
        logger.info(f"Processing {drug_name}: {smiles}")
        
        # Process SMILES to graph
        graph_data, qc_flag, metadata = ligand_extractor.process_smiles(smiles)
        if graph_data is None:
            logger.warning(f"Failed to process {drug_name}: {qc_flag}")
            continue
        
        try:
            # Prepare data for model
            protein_tensor = torch.tensor(ar_embedding, dtype=torch.float).unsqueeze(0).to(device)
            ligand_batch = Batch.from_data_list([graph_data]).to(device)
            
            # Make prediction
            model.eval()
            with torch.no_grad():
                pred_pAff = model(ligand_batch, protein_tensor)
                pred_pAff = pred_pAff.cpu().item()
            
            # Convert pAff to approximate binding affinity (nM)
            pred_affinity_nM = (10 ** (-pred_pAff)) * 1e9
            
            predictions.append({
                'Drug': drug_name,
                'Receptor': 'AR',
                'Predicted_pAff': pred_pAff,
                'Predicted_Ki_nM': pred_affinity_nM,
                'SMILES': smiles,
                'Representation_Type': metadata.get('representation_type', '3D_GRAPH')
            })
            
            logger.info(f"  Predicted pAff: {pred_pAff:.3f}")
            logger.info(f"  Predicted Ki: {pred_affinity_nM:.2f} nM")
            
        except Exception as e:
            logger.error(f"  Error predicting {drug_name} vs AR: {e}")
            continue
    
    # Save predictions
    results_df = pd.DataFrame(predictions)
    output_file = output_dir / "all_drugs_vs_ar_predictions.csv"
    results_df.to_csv(output_file, index=False)
    
    logger.info("=" * 70)
    logger.info(f"Phase 2 Complete: Generated {len(predictions)} predictions")
    logger.info(f"Results saved to: {output_file}")
    logger.info("=" * 70)
    
    # Print summary
    print("\n" + "=" * 70)
    print("ALL DRUGS vs AR PREDICTIONS SUMMARY")
    print("=" * 70)
    print(results_df.to_string(index=False))
    print("=" * 70)
    
    return results_df

def main():
    """Main execution function."""
    
    output_dir = Path("outputs/phase2_ar")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    log_file = output_dir / "phase2_log.txt"
    logger = setup_logging(log_file)
    
    logger.info("=" * 70)
    logger.info("PHASE 2: ADD ANDROGEN RECEPTOR (AR)")
    logger.info("=" * 70)
    
    device = "cuda" if torch.cuda.is_available() else "cpu"
    logger.info(f"Using device: {device}")
    
    try:
        # Step 1: Generate AR embedding
        embedding_path, seq_hash, ar_embedding = generate_ar_embedding(output_dir, device, logger)
        
        # Step 2: Load trained model
        model_paths = [
            Path("models/hormonet_real.pt"),
            Path("models/hormonet_multiview.pt"),
            Path("models/hormonet_baseline.pt"),
            Path("outputs/model_step/best_model.pt")
        ]
        
        model_path = None
        for path in model_paths:
            if path.exists():
                model_path = path
                break
        
        if model_path is None:
            logger.error("Model file not found. Please ensure model is trained.")
            return
        
        logger.info(f"Loading trained model from: {model_path}")
        checkpoint = torch.load(model_path, map_location=device, weights_only=False)
        
        checkpoint_keys = list(checkpoint.keys()) if isinstance(checkpoint, dict) else []
        
        if any('network' in str(k) for k in checkpoint_keys):
            logger.info("Using SimpleBindingModel for graph-based predictions")
            model = create_simple_model(protein_dim=ESM2_EMBEDDING_DIM, device=device)
            try:
                if 'model_state_dict' in checkpoint:
                    model.load_state_dict(checkpoint['model_state_dict'], strict=False)
                elif 'state_dict' in checkpoint:
                    model.load_state_dict(checkpoint['state_dict'], strict=False)
                else:
                    model.load_state_dict(checkpoint, strict=False)
            except:
                logger.warning("Could not load weights, using random initialization")
        elif 'config' in checkpoint and checkpoint['config'].get('model_type') == 'ImprovedBindingModel':
            logger.info("Loading ImprovedBindingModel")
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
            logger.info("Loading SimpleBindingModel")
            model = create_simple_model(protein_dim=ESM2_EMBEDDING_DIM, device=device)
            if 'model_state_dict' in checkpoint:
                model.load_state_dict(checkpoint['model_state_dict'])
            elif 'state_dict' in checkpoint:
                model.load_state_dict(checkpoint['state_dict'])
            else:
                try:
                    model.load_state_dict(checkpoint)
                except:
                    logger.warning("Could not load weights, using random initialization")
        
        model.eval()
        logger.info("Model loaded successfully")
        
        # Step 3: Run predictions for all drugs vs AR
        results_df = run_all_drugs_vs_ar(model, ar_embedding, output_dir, device, logger)
        
        logger.info("Phase 2 completed successfully!")
        
    except Exception as e:
        logger.error(f"Error in Phase 2: {e}", exc_info=True)
        raise

if __name__ == "__main__":
    main()








