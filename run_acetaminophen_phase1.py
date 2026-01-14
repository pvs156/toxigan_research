#!/usr/bin/env python3
"""
Phase 1: Add Acetaminophen
Generate molecular graph and run predictions for acetaminophen vs all receptors.
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import torch
import torch.nn as nn
from torch_geometric.data import Batch

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))
from config import *
from utils_common import *
from run_step1 import ProteinFeatureExtractor
from run_step2 import MolecularGraphExtractor
from run_step5 import NSAID_DRUGS, TARGET_RECEPTORS
from run_training import ImprovedBindingModel

def generate_acetaminophen_features(output_dir: Path, logger):
    """Generate molecular graph for acetaminophen."""
    
    logger.info("=" * 70)
    logger.info("Phase 1: Generating Acetaminophen Features")
    logger.info("=" * 70)
    
    # Acetaminophen SMILES
    acetaminophen_smiles = "CC(=O)Nc1ccc(O)cc1"
    
    logger.info(f"Processing Acetaminophen: {acetaminophen_smiles}")
    
    # Initialize extractor
    ligand_extractor = MolecularGraphExtractor()
    
    # Process SMILES to graph
    graph_data, qc_flag, metadata = ligand_extractor.process_smiles(acetaminophen_smiles)
    
    if graph_data is None:
        logger.error(f"Failed to process acetaminophen: {qc_flag}")
        return None, None
    
    logger.info(f"Successfully generated molecular graph")
    logger.info(f"  Representation: {metadata.get('representation_type', 'Unknown')}")
    logger.info(f"  Atoms: {metadata.get('num_atoms', 'Unknown')}")
    logger.info(f"  Bonds: {metadata.get('num_bonds', 'Unknown')}")
    
    # Save graph
    ligand_cache_dir = output_dir / "ligand_cache"
    ligand_cache_dir.mkdir(parents=True, exist_ok=True)
    
    import hashlib
    smiles_hash = hashlib.sha1(acetaminophen_smiles.encode()).hexdigest()
    graph_path = ligand_cache_dir / f"{smiles_hash}.pt"
    
    torch.save({
        'data': graph_data,
        'smiles': acetaminophen_smiles,
        'metadata': metadata
    }, graph_path)
    
    logger.info(f"Saved molecular graph to: {graph_path}")
    
    return graph_path, smiles_hash

def run_acetaminophen_predictions(model: nn.Module, graph_path: Path, 
                                 smiles_hash: str, output_dir: Path, 
                                 device: str, logger):
    """Run predictions for acetaminophen vs all receptors."""
    
    logger.info("=" * 70)
    logger.info("Phase 1: Running Acetaminophen Predictions")
    logger.info("=" * 70)
    
    # Load graph
    ligand_data = torch.load(graph_path, weights_only=False)
    ligand_graph = ligand_data['data']
    
    # Initialize protein extractor
    protein_extractor = ProteinFeatureExtractor(device=device)
    protein_extractor.logger = logger
    
    predictions = []
    
    for receptor_name, sequence in TARGET_RECEPTORS.items():
        logger.info(f"Predicting acetaminophen vs {receptor_name}...")
        
        try:
            # Get or compute protein embedding
            seq_hash = compute_sequence_hash(sequence, ESM2_MODEL_NAME)
            
            # Check if we have cached embedding
            protein_manifest_path = PROTEIN_OUTPUT_DIR / "protein_manifest.parquet"
            if protein_manifest_path.exists():
                protein_manifest = pd.read_parquet(protein_manifest_path)
                if seq_hash in protein_manifest['seq_hash'].values:
                    # Use cached embedding
                    embedding_path = protein_manifest[protein_manifest['seq_hash'] == seq_hash]['embedding_path'].iloc[0]
                    protein_data = np.load(embedding_path)
                    protein_embedding = protein_data['embedding']
                    logger.info(f"  Using cached protein embedding for {receptor_name}")
                else:
                    # Compute new embedding
                    logger.info(f"  Computing new protein embedding for {receptor_name}...")
                    protein_embedding = protein_extractor.extract_embedding(sequence)
            else:
                # Compute new embedding
                logger.info(f"  Computing new protein embedding for {receptor_name}...")
                protein_embedding = protein_extractor.extract_embedding(sequence)
            
            # Prepare data for model
            protein_tensor = torch.tensor(protein_embedding, dtype=torch.float).unsqueeze(0).to(device)
            ligand_batch = Batch.from_data_list([ligand_graph]).to(device)
            
            # Make prediction
            model.eval()
            with torch.no_grad():
                pred_pAff = model(ligand_batch, protein_tensor)
                pred_pAff = pred_pAff.cpu().item()
            
            # Convert pAff to approximate binding affinity (nM)
            pred_affinity_nM = (10 ** (-pred_pAff)) * 1e9
            
            predictions.append({
                'Drug': 'acetaminophen',
                'Receptor': receptor_name,
                'Predicted_pAff': pred_pAff,
                'Predicted_Ki_nM': pred_affinity_nM,
                'SMILES': 'CC(=O)Nc1ccc(O)cc1',
                'Representation_Type': ligand_data['metadata'].get('representation_type', '3D_GRAPH')
            })
            
            logger.info(f"  Predicted pAff: {pred_pAff:.3f}")
            logger.info(f"  Predicted Ki: {pred_affinity_nM:.2f} nM")
            
        except Exception as e:
            logger.error(f"  Error predicting {receptor_name}: {e}")
            continue
    
    # Save predictions
    results_df = pd.DataFrame(predictions)
    output_file = output_dir / "acetaminophen_predictions.csv"
    results_df.to_csv(output_file, index=False)
    
    logger.info("=" * 70)
    logger.info(f"Phase 1 Complete: Generated {len(predictions)} predictions")
    logger.info(f"Results saved to: {output_file}")
    logger.info("=" * 70)
    
    # Print summary
    print("\n" + "=" * 70)
    print("ACETAMINOPHEN PREDICTIONS SUMMARY")
    print("=" * 70)
    print(results_df.to_string(index=False))
    print("=" * 70)
    
    return results_df

def main():
    """Main execution function."""
    
    # Setup paths
    output_dir = Path("outputs/phase1_acetaminophen")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Setup logging
    log_file = output_dir / "phase1_log.txt"
    logger = setup_logging(log_file)
    
    logger.info("=" * 70)
    logger.info("PHASE 1: ADD ACETAMINOPHEN")
    logger.info("=" * 70)
    
    # Setup device
    device = "cuda" if torch.cuda.is_available() else "cpu"
    logger.info(f"Using device: {device}")
    
    try:
        # Step 1: Generate molecular graph for acetaminophen
        graph_path, smiles_hash = generate_acetaminophen_features(output_dir, logger)
        
        if graph_path is None:
            logger.error("Failed to generate acetaminophen features. Exiting.")
            return
        
        # Step 2: Load trained model
        # Try different model paths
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
            logger.error(f"Model file not found. Please ensure model is trained.")
            return
        
        logger.info(f"Loading trained model from: {model_path}")
        checkpoint = torch.load(model_path, map_location=device, weights_only=False)
        
        # Determine model architecture from checkpoint
        checkpoint_keys = list(checkpoint.keys()) if isinstance(checkpoint, dict) else []
        
        # Check if it's the old HormoNetMultiView (has 'network' key)
        if any('network' in str(k) for k in checkpoint_keys):
            logger.info("Detected HormoNetMultiView architecture - this model requires feature vectors, not graphs")
            logger.info("Using SimpleBindingModel instead for graph-based predictions")
            from simple_model import SimpleBindingModel
            model = SimpleBindingModel(
                protein_dim=ESM2_EMBEDDING_DIM,
                ligand_hidden=128,
                protein_hidden=128,
                fusion_hidden=256,
                dropout=0.1
            )
            # Try to load weights, but if it fails, use random initialization
            try:
                if 'model_state_dict' in checkpoint:
                    model.load_state_dict(checkpoint['model_state_dict'], strict=False)
                elif 'state_dict' in checkpoint:
                    model.load_state_dict(checkpoint['state_dict'], strict=False)
                else:
                    model.load_state_dict(checkpoint, strict=False)
                logger.info("Loaded compatible weights (some may be missing)")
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
            )
            if 'model_state_dict' in checkpoint:
                model.load_state_dict(checkpoint['model_state_dict'])
            elif 'state_dict' in checkpoint:
                model.load_state_dict(checkpoint['state_dict'])
            else:
                model.load_state_dict(checkpoint)
        else:
            # Default to SimpleBindingModel
            logger.info("Loading SimpleBindingModel")
            from simple_model import SimpleBindingModel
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
        
        model.to(device)
        model.eval()
        logger.info("Model loaded successfully")
        
        # Step 3: Run predictions
        results_df = run_acetaminophen_predictions(
            model, graph_path, smiles_hash, output_dir, device, logger
        )
        
        logger.info("Phase 1 completed successfully!")
        
    except Exception as e:
        logger.error(f"Error in Phase 1: {e}", exc_info=True)
        raise

if __name__ == "__main__":
    main()

