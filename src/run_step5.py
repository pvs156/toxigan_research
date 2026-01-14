#!/usr/bin/env python3
"""
Stage 5: Evaluation & Inference

Evaluate trained model on held-out scaffolds and generate predictions 
for new NSAID drugs.
"""
import os
import sys
import json
import time
import argparse
from pathlib import Path
from typing import Dict, List, Tuple, Optional

import pandas as pd
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import mean_squared_error, mean_absolute_error
from scipy.stats import spearmanr, pearsonr

# Add src to path
sys.path.append(str(Path(__file__).parent))
from config import *
from utils_common import *
from model_architectures import create_model
from run_step3 import BindingAffinityDataset
from run_step4 import BindingDataLoader, compute_metrics

# NSAID drugs for inference (including acetaminophen)
NSAID_DRUGS = {
    "ibuprofen": "CC(C)Cc1ccc(C(C)C(=O)O)cc1",
    "naproxen": "COc1ccc2cc(C(C)C(=O)O)ccc2c1", 
    "aspirin": "CC(=O)Oc1ccccc1C(=O)O",
    "celecoxib": "Cc1ccc(-c2cc(C(F)(F)F)nn2-c2ccc(S(N)(=O)=O)cc2)cc1",
    "diclofenac": "O=C(O)Cc1ccccc1Nc1c(Cl)cccc1Cl",
    "indomethacin": "COc1ccc2c(c1)c(CC(=O)O)c(C)n2C(=O)c1ccc(Cl)cc1",
    "meloxicam": "Cc1cnc(NC(=O)C2=C(O)c3ccccc3S(=O)(=O)N2C)s1",
    "piroxicam": "Cc1cnc(NC(=O)C2=C(O)c3ccccc3S(=O)(=O)N2C)s1",
    "acetaminophen": "CC(=O)Nc1ccc(O)cc1"  # Tylenol - added for sex-dependent analysis
}

# Target receptors for inference
TARGET_RECEPTORS = {
    "ESR1": "MTELKAKGPRAPHVAGGPPSPEVGSPLLCRPAAGPFPGSQTSDTLPEVSAIPISLDGLLFPRPCQGQDPSDEKTQDQQSLSDVEGAYSRAEATRGAGGSSSSPPEKDSGLLDSVLDTLLAPSGPGQSQPSPPACEVTSSWCLFGPELPEDPPAAPATQRVLSPLMSRSGCKVGDSSGTAAAHKVLPRGLSPARQLLLPASESPHWSGAPVKPSPQAAAVEVEEEDGSESEESAGPLLKGKPRALGGAAAGGGAAAVPPGAAAGGVALVPKEDSRFSAPRVALVEQDAPMAPGRSPLATTVMDFIHVPILPLNHALLAARTRQLLEDESYDGGAGAASAFAPPRSSPCASSTPVAVGDFPDCAYPPDAEPKDDAYPLYSDFQPPALKIKEEEEGAEASARSPRSYLVAGANPAAFPDFPLGPPPPLPPRATPSRPGEAAVTAAPASASVSSASSSGSTLECILYKAEGAPPQQGPFAPPPCKAPGASGCLLPRDGLPSTSASAAAAGAAPALYPALGLNGLPQLGYQAAVLKEGLPQVYPPYLNYLRPDSEASQSPQYSFESLPQKICLICGDEASGCHYGVLTCGSCKVFFKRAMEGQHNYLCAGRNDCIVDKIRRKNCPACRLRKCCQAGMVLGGRKFKKFNKVRVVRALDAVALPQPVGVPNESQALSQRFTFSPGQDIQLIPPLINLLMSIEPDVIYAGHDNTKPDTSSSLLTSLNQLGERQLLSVVKWSKSLPGFRNLHIDDQITLIQYSWMSLMVFGLGWRSYKHVSGQMLYFAPDLILNEQRMKESSFYSLCLTMWQIPQEFVKLQVSQEEFLCMKVLLLLNTIPLEGLRSQTQFEEMRSSYIRELIKAIGLRQKGVVSSSQRFYQLTKLLDNLHDLVKQLHLYCLNTFIQSRALSVEFPEMMSEVIAAQLPKILAGMVKPLLFHKK",
    "ESR2": "MEIKNSPSSLSSPASYNCSQSILPLEHGPIYIPSSYVDNRHEYSAMTFYSPAVMNYSVPGSTSNLDGGPVRLSTSPNVLWPTSGHLSPLATHCQSSLLYAEPQKSPWCEARSLEHTLPVNRETLKRKLSGSSCASPVTSPNAKRDAHFCPVCSDYASGYHYGVWSCEGCKAFFKRSIQGHNDYICPATNQCTIDKNRRKSCQACRLRKCYEVGMVKCGSRRERCGYRIVRRQRSSSEQVHCLSKAKRNGGHAPRVKELLLSTLSPEQLVLTLLEAEPPNVLVSRPSMPFTEASMMMSLTKLADKELVHMIGWAKKIPGFVELSLLDQVRLLESCWMEVLMVGLMWRSIDHPGKLIFAPDLVLDRDEGKCVEGILEIFDMLLATTSRFRELKLQHKEYLCVKAMILLNSSMYPLASANQEAESSRKLTHLLNAVTDALVWVIAKSGISSQQQSVRLANLLMLLSHVRHISNKGMEHLLSMKCKNVVPVYDLLLEMLNAHTLRGYKSSISGSECSSTEDSKNKESSQNLQSQ",
    "AR": "MEVQLGLGRVYPRPPSKTYRGAFQNLFQSVREVIQNPGPRHPEAASAAPPGASLLLLQQQQQQQQQQQQQQQQQQQQQQQETSPRQQQQQQGEDGSPQAHRRGPTGYLVLDEEQQPSQPQSALECHPERGCVPEPGAAVAASKGLPQQLPAPPDEDDSAAPSTLSLLGPTFPGLSSCSADLKDILSEASTMQLLQQQQQEAVSEGSSSGRAREASGAPTSSKDNYLGGTSTISDNAKELCKAVSVSMGLGVEALEHLSPGEQLRGDCMYAPLLGVPPAVRPTPCAPLAECKGSLLDDSAGKSTEDTAEYSPFKGGYTKGLEGESLGCSGSAAAGSSGTLELPSTLSLYKSGALDEAAAYQSRDYYNFPLALAGPPPPPPPPHPHARIKLENPLDYGSAWAAAAAQCRYGDLASLHGAGAAGPGSGSPSAAASSSWHTLFTAEEGQLYGPCGGGGGGGGGGGGGGGGGGGGGGGEAGAVAPYGYTRPPQGLAGQESDFTAPDVWYPGGMVSRVPYPSPTCVKSEMGPWMDSYSGPYGDMRLETARDHVLPIDYYFPPQKTCLICGDEASGCHYGALTCGSCKVFFKRAAEGKQKYLCASRNDCTIDKFRRKNCPSCRLRKCYEAGMTLGARKLKKLGNLKLQEEGEASSTTSPTEETTQKLTVSHIEGYECQPIFLNVLEAIEPGVVCAGHDNNQPDSFAALLSSLNELGERQLVHVVKWAKALPGFRNLHVDDQMAVIQYSWMGLMVFAMGWRSFTNVNSRMLYFAPDLVFNEYRMHKSRMYSQCVRMRHLSQEFGWLQITPQEFLCMKALLLFSIIPVDGLKNQKFFDELRMNYIKELDRIIACKRKNPTSCSRRFYQLTKLLDSVQPIARELHQFTFDLLIKSHMVSVDFPEMMAEIISVQVPKILSGKVKPIYFHTQ"  # Androgen Receptor (Male hormone) - added for sex-dependent analysis
}

def plot_predictions_vs_actual(y_true: np.ndarray, y_pred: np.ndarray, 
                              output_path: Path, title: str = "Predictions vs Actual"):
    """Plot predictions vs actual values."""
    plt.figure(figsize=(8, 8))
    
    # Scatter plot
    plt.scatter(y_true, y_pred, alpha=0.6, s=50)
    
    # Perfect prediction line
    min_val = min(y_true.min(), y_pred.min())
    max_val = max(y_true.max(), y_pred.max())
    plt.plot([min_val, max_val], [min_val, max_val], 'r--', lw=2, label='Perfect Prediction')
    
    # Compute metrics for display
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    mae = mean_absolute_error(y_true, y_pred)
    pearson_r, _ = pearsonr(y_true, y_pred)
    spearman_r, _ = spearmanr(y_true, y_pred)
    
    # Add metrics text
    metrics_text = f'RMSE: {rmse:.3f}\nMAE: {mae:.3f}\nPearson R: {pearson_r:.3f}\nSpearman R: {spearman_r:.3f}'
    plt.text(0.05, 0.95, metrics_text, transform=plt.gca().transAxes, 
             verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
    
    plt.xlabel('Actual pAff')
    plt.ylabel('Predicted pAff')
    plt.title(title)
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # Equal aspect ratio
    plt.axis('equal')
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()

def plot_residuals(y_true: np.ndarray, y_pred: np.ndarray, output_path: Path):
    """Plot residual analysis."""
    residuals = y_pred - y_true
    
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    
    # Residuals vs predicted
    axes[0].scatter(y_pred, residuals, alpha=0.6)
    axes[0].axhline(y=0, color='r', linestyle='--')
    axes[0].set_xlabel('Predicted pAff')
    axes[0].set_ylabel('Residuals (Pred - Actual)')
    axes[0].set_title('Residuals vs Predicted')
    axes[0].grid(True, alpha=0.3)
    
    # Residual histogram
    axes[1].hist(residuals, bins=30, alpha=0.7, edgecolor='black')
    axes[1].axvline(x=0, color='r', linestyle='--')
    axes[1].set_xlabel('Residuals')
    axes[1].set_ylabel('Frequency')
    axes[1].set_title('Residual Distribution')
    axes[1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()

def evaluate_model(model: nn.Module, dataloader: DataLoader, device: str, 
                  output_dir: Path, split_name: str) -> Dict[str, float]:
    """Evaluate model on a dataset split."""
    model.eval()
    
    all_preds = []
    all_targets = []
    all_seq_hashes = []
    all_smiles_hashes = []
    
    with torch.no_grad():
        for batch in dataloader:
            ligand_batch = batch['ligand_batch'].to(device)
            protein_vectors = batch['protein_vectors'].to(device)
            targets = batch['pAff'].to(device)
            
            predictions = model(ligand_batch, protein_vectors)
            
            all_preds.extend(predictions.cpu().numpy())
            all_targets.extend(targets.cpu().numpy())
            all_seq_hashes.extend(batch['seq_hashes'])
            all_smiles_hashes.extend(batch['smiles_hashes'])
    
    y_true = np.array(all_targets)
    y_pred = np.array(all_preds)
    
    # Compute metrics
    metrics = compute_metrics(y_true, y_pred)
    
    # Create predictions DataFrame
    predictions_df = pd.DataFrame({
        'seq_hash': all_seq_hashes,
        'smiles_hash': all_smiles_hashes,
        'actual_pAff': y_true,
        'predicted_pAff': y_pred,
        'residual': y_pred - y_true,
        'abs_error': np.abs(y_pred - y_true)
    })
    
    # Save predictions
    predictions_df.to_csv(output_dir / f"{split_name}_predictions.csv", index=False)
    
    # Plot results
    plot_predictions_vs_actual(y_true, y_pred, 
                              output_dir / f"{split_name}_predictions_vs_actual.png",
                              f"{split_name.title()} Set: Predictions vs Actual")
    
    plot_residuals(y_true, y_pred, output_dir / f"{split_name}_residuals.png")
    
    return metrics

def generate_nsaid_predictions(model: nn.Module, protein_manifest: pd.DataFrame,
                              output_dir: Path, device: str, logger) -> pd.DataFrame:
    """Generate predictions for NSAID drugs against target receptors."""
    from run_step1 import ProteinFeatureExtractor
    from run_step2 import MolecularGraphExtractor
    
    logger.info("Generating NSAID predictions...")
    
    # Initialize extractors
    protein_extractor = ProteinFeatureExtractor(device=device)
    protein_extractor.logger = logger
    ligand_extractor = MolecularGraphExtractor()
    
    predictions = []
    
    for drug_name, smiles in NSAID_DRUGS.items():
        logger.info(f"Processing {drug_name}: {smiles}")
        
        # Process SMILES to graph
        graph_data, qc_flag, metadata = ligand_extractor.process_smiles(smiles)
        if graph_data is None:
            logger.warning(f"Failed to process {drug_name}: {qc_flag}")
            continue
        
        for receptor_name, sequence in TARGET_RECEPTORS.items():
            logger.info(f"  vs {receptor_name}")
            
            try:
                # Get or compute protein embedding
                seq_hash = compute_sequence_hash(sequence, ESM2_MODEL_NAME)
                
                # Check if we have this protein in our manifest
                if seq_hash in protein_manifest['seq_hash'].values:
                    # Use cached embedding
                    embedding_path = protein_manifest[protein_manifest['seq_hash'] == seq_hash]['embedding_path'].iloc[0]
                    protein_data = np.load(embedding_path)
                    protein_embedding = protein_data['embedding']
                else:
                    # Compute new embedding
                    protein_embedding = protein_extractor.extract_embedding(sequence)
                
                # Prepare data for model
                protein_tensor = torch.tensor(protein_embedding, dtype=torch.float).unsqueeze(0).to(device)
                graph_data_batch = graph_data.to(device)
                
                # Add batch dimension to graph
                graph_data_batch.batch = torch.zeros(graph_data_batch.z.size(0), dtype=torch.long).to(device)
                
                # Make prediction
                model.eval()
                with torch.no_grad():
                    pred_pAff = model(graph_data_batch, protein_tensor)
                    pred_pAff = pred_pAff.cpu().item()
                
                # Convert pAff to approximate binding affinity (nM)
                # pAff = -log10(M), so M = 10^(-pAff)
                # Convert M to nM: nM = M * 1e9
                pred_affinity_nM = (10 ** (-pred_pAff)) * 1e9
                
                predictions.append({
                    'drug_name': drug_name,
                    'drug_smiles': smiles,
                    'receptor_name': receptor_name,
                    'predicted_pAff': pred_pAff,
                    'predicted_affinity_nM': pred_affinity_nM,
                    'binding_strength': 'Strong' if pred_pAff > 7 else 'Moderate' if pred_pAff > 5 else 'Weak'
                })
                
            except Exception as e:
                logger.error(f"Failed to predict {drug_name} vs {receptor_name}: {e}")
                continue
    
    predictions_df = pd.DataFrame(predictions)
    
    if len(predictions_df) > 0:
        # Sort by predicted affinity
        predictions_df = predictions_df.sort_values('predicted_pAff', ascending=False)
        
        # Save predictions
        predictions_df.to_csv(output_dir / "nsaid_predictions.csv", index=False)
        
        # Create visualization
        plt.figure(figsize=(12, 8))
        
        # Pivot for heatmap
        heatmap_data = predictions_df.pivot(index='drug_name', columns='receptor_name', values='predicted_pAff')
        
        sns.heatmap(heatmap_data, annot=True, fmt='.2f', cmap='viridis', 
                   cbar_kws={'label': 'Predicted pAff'})
        plt.title('NSAID Drug-Receptor Binding Predictions')
        plt.xlabel('Receptor')
        plt.ylabel('Drug')
        plt.tight_layout()
        plt.savefig(output_dir / "nsaid_heatmap.png", dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Generated {len(predictions_df)} NSAID predictions")
    
    return predictions_df

def main():
    parser = argparse.ArgumentParser(description="Stage 5: Evaluation & Inference")
    parser.add_argument("--model-dir", type=Path, default=MODEL_OUTPUT_DIR,
                       help="Model directory")
    parser.add_argument("--dataset-dir", type=Path, default=DATASET_OUTPUT_DIR,
                       help="Dataset directory")
    parser.add_argument("--protein-dir", type=Path, default=PROTEIN_OUTPUT_DIR,
                       help="Protein features directory")
    parser.add_argument("--ligand-dir", type=Path, default=LIGAND_OUTPUT_DIR,
                       help="Ligand features directory")
    parser.add_argument("--output-dir", type=Path, default=EVAL_OUTPUT_DIR,
                       help="Output directory")
    parser.add_argument("--model-file", type=str, default="best_model.pt",
                       help="Model file to load")
    parser.add_argument("--device", type=str, default=DEVICE,
                       help="Device for inference")
    parser.add_argument("--generate-nsaid", action="store_true",
                       help="Generate NSAID predictions")
    
    args = parser.parse_args()
    
    # Set up
    set_random_seeds()
    create_output_directories()
    
    # Set up logging
    log_file = args.output_dir / "run_log.txt"
    logger = setup_logging(log_file)
    
    logger.info("=== Stage 5: Evaluation & Inference ===")
    logger.info(f"Model directory: {args.model_dir}")
    logger.info(f"Output directory: {args.output_dir}")
    logger.info(f"Device: {args.device}")
    
    # Load model
    logger.info(f"Loading model: {args.model_file}")
    model_path = args.model_dir / args.model_file
    
    if not model_path.exists():
        logger.error(f"Model file not found: {model_path}")
        return
    
    checkpoint = torch.load(model_path, map_location=args.device)
    model_config = checkpoint.get('config', {})
    
    # Create model
    model = create_model(gnn_type=model_config.get('gnn_type', 'schnet'))
    model.load_state_dict(checkpoint['model_state_dict'])
    model.to(args.device)
    model.eval()
    
    logger.info(f"Loaded {model_config.get('gnn_type', 'schnet')} model")
    
    # Load dataset
    logger.info("Loading dataset...")
    
    samples_df = pd.read_parquet(args.dataset_dir / "samples.parquet")
    protein_manifest = pd.read_parquet(args.protein_dir / "protein_manifest.parquet")
    ligand_manifest = pd.read_parquet(args.ligand_dir / "ligand_manifest.parquet")
    
    # Load split indices
    train_indices = pd.read_parquet(args.dataset_dir / "index_train.parquet")['sample_idx'].values
    val_indices = pd.read_parquet(args.dataset_dir / "index_val.parquet")['sample_idx'].values
    test_indices = pd.read_parquet(args.dataset_dir / "index_test.parquet")['sample_idx'].values
    
    logger.info(f"Dataset sizes: Train={len(train_indices)}, Val={len(val_indices)}, Test={len(test_indices)}")
    
    # Create datasets and loaders
    train_dataset = BindingAffinityDataset(samples_df.iloc[train_indices], protein_manifest, ligand_manifest)
    val_dataset = BindingAffinityDataset(samples_df.iloc[val_indices], protein_manifest, ligand_manifest)
    test_dataset = BindingAffinityDataset(samples_df.iloc[test_indices], protein_manifest, ligand_manifest)
    
    train_loader = BindingDataLoader(train_dataset, batch_size=64, shuffle=False).get_dataloader()
    val_loader = BindingDataLoader(val_dataset, batch_size=64, shuffle=False).get_dataloader()
    test_loader = BindingDataLoader(test_dataset, batch_size=64, shuffle=False).get_dataloader()
    
    # Evaluate on all splits
    logger.info("Evaluating model on all splits...")
    
    start_time = time.time()
    
    train_metrics = evaluate_model(model, train_loader, args.device, args.output_dir, "train")
    val_metrics = evaluate_model(model, val_loader, args.device, args.output_dir, "val")
    test_metrics = evaluate_model(model, test_loader, args.device, args.output_dir, "test")
    
    # Log results
    logger.info("=== Evaluation Results ===")
    
    for split_name, metrics in [("Train", train_metrics), ("Val", val_metrics), ("Test", test_metrics)]:
        logger.info(f"{split_name} Results:")
        logger.info(f"  RMSE: {metrics['rmse']:.4f}")
        logger.info(f"  MAE: {metrics['mae']:.4f}")
        logger.info(f"  Pearson R: {metrics['pearson_r']:.4f} (p={metrics['pearson_p']:.2e})")
        logger.info(f"  Spearman R: {metrics['spearman_r']:.4f} (p={metrics['spearman_p']:.2e})")
    
    # Generate NSAID predictions if requested
    nsaid_predictions = None
    if args.generate_nsaid:
        nsaid_predictions = generate_nsaid_predictions(model, protein_manifest, 
                                                     args.output_dir, args.device, logger)
        
        if len(nsaid_predictions) > 0:
            logger.info("=== Top NSAID Predictions ===")
            top_predictions = nsaid_predictions.head(10)
            for _, row in top_predictions.iterrows():
                logger.info(f"{row['drug_name']} vs {row['receptor_name']}: "
                           f"pAff={row['predicted_pAff']:.2f}, "
                           f"~{row['predicted_affinity_nM']:.1f} nM ({row['binding_strength']})")
    
    # Save comprehensive results
    results = {
        'model_config': model_config,
        'evaluation_metrics': {
            'train': train_metrics,
            'val': val_metrics,
            'test': test_metrics
        },
        'nsaid_predictions': nsaid_predictions.to_dict('records') if nsaid_predictions is not None else None,
        'evaluation_time': time.time() - start_time
    }
    
    with open(args.output_dir / "evaluation_results.json", 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    logger.info(f"=== Stage 5 Complete ===")
    logger.info(f"Evaluation time: {results['evaluation_time']:.2f} seconds")
    logger.info(f"Results saved to: {args.output_dir}")

if __name__ == "__main__":
    main()





