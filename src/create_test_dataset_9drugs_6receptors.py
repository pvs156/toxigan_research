#!/usr/bin/env python3
"""
Create test dataset with 9 drugs × 6 receptors = 54 predictions.

This script:
1. Loads 9 drugs (8 NSAIDs + acetaminophen)
2. Loads 6 receptors (ESR1, ESR2, AR, PR, ERRg, SHBG)
3. Generates protein embeddings and ligand graphs
4. Creates a test dataset for prediction
"""

import os
import sys
import json
import hashlib
import argparse
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
import numpy as np
import torch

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

def get_9_drugs() -> Dict[str, str]:
    """Get SMILES for the 9 drugs."""
    return {
        "ibuprofen": "CC(C)Cc1ccc(C(C)C(=O)O)cc1",
        "naproxen": "COc1ccc2cc(C(C)C(=O)O)ccc2c1",
        "aspirin": "CC(=O)Oc1ccccc1C(=O)O",
        "celecoxib": "Cc1ccc(-c2cc(C(F)(F)F)nn2-c2ccc(S(N)(=O)=O)cc2)cc1",
        "diclofenac": "O=C(O)Cc1ccccc1Nc1c(Cl)cccc1Cl",
        "indomethacin": "COc1ccc2c(c1)c(CC(=O)O)c(C)n2C(=O)c1ccc(Cl)cc1",
        "meloxicam": "Cc1cnc(NC(=O)C2=C(O)c3ccccc3S(=O)(=O)N2C)s1",
        "piroxicam": "Cc1cnc(NC(=O)C2=C(O)c3ccccc3S(=O)(=O)N2C)s1",
        "acetaminophen": "CC(=O)Nc1ccc(O)cc1"
    }

def get_6_receptors() -> Dict[str, str]:
    """Get sequences for the 6 receptors."""
    receptors = {}
    
    # ESR1 and ESR2 - we already have these
    # Try to load from existing files
    try:
        from run_step5 import TARGET_RECEPTORS
        if 'ESR1' in TARGET_RECEPTORS:
            receptors['ESR1'] = TARGET_RECEPTORS['ESR1']
        if 'ESR2' in TARGET_RECEPTORS:
            receptors['ESR2'] = TARGET_RECEPTORS['ESR2']
        if 'AR' in TARGET_RECEPTORS:
            receptors['AR'] = TARGET_RECEPTORS['AR']
    except:
        pass
    
    # If not found, use default sequences
    if 'ESR1' not in receptors:
        receptors['ESR1'] = "MTELKAKGPRAPHVAGGPPSPEVGSPLLCRPAAGPFPGSQTSDTLPEVSAIPISLDGLLFPRPCQGQDPSDEKTQDQQSLSDVEGAYSRAEATRGAGGSSSSPPEKDSGLLDSVLDTLLAPSGPGQSQPSPPACEVTSSWCLFGPELPEDPPAAPATQRVLSPLMSRSGCKVGDSSGTAAAHKVLPRGLSPARQLLLPASESPHWSGAPVKPSPQAAAVEVEEEDGSESEESAGPLLKGKPRALGGAAAGGGAAAVPPGAAAGGVALVPKEDSRFSAPRVALVEQDAPMAPGRSPLATTVMDFIHVPILPLNHALLAARTRQLLEDESYDGGAGAASAFAPPRSSPCASSTPVAVGDFPDCAYPPDAEPKDDAYPLYSDFQPPALKIKEEEEGAEASARSPRSYLVAGANPAAFPDFPLGPPPPLPPRATPSRPGEAAVTAAPASASVSSASSSGSTLECILYKAEGAPPQQGPFAPPPCKAPGASGCLLPRDGLPSTSASAAAAGAAPALYPALGLNGLPQLGYQAAVLKEGLPQVYPPYLNYLRPDSEASQSPQYSFESLPQKICLICGDEASGCHYGVLTCGSCKVFFKRAMEGQHNYLCAGRNDCIVDKIRRKNCPACRLRKCCQAGMVLGGRKFKKFNKVRVVRALDAVALPQPVGVPNESQALSQRFTFSPGQDIQLIPPLINLLMSIEPDVIYAGHDNTKPDTSSSLLTSLNQLGERQLLSVVKWSKSLPGFRNLHIDDQITLIQYSWMSLMVFGLGWRSYKHVSGQMLYFAPDLILNEQRMKESSFYSLCLTMWQIPQEFVKLQVSQEEFLCMKVLLLLNTIPLEGLRSQTQFEEMRSSYIRELIKAIGLRQKGVVSSSQRFYQLTKLLDNLHDLVKQLHLYCLNTFIQSRALSVEFPEMMSEVIAAQLPKILAGMVKPLLFHKK"
    
    if 'ESR2' not in receptors:
        receptors['ESR2'] = "MEIKNSPSSLSSPASYNCSQSILPLEHGPIYIPSSYVDNRHEYSAMTFYSPAVMNYSVPGSTSNLDGGPVRLSTSPNVLWPTSGHLSPLATHCQSSLLYAEPQKSPWCEARSLEHTLPVNRETLKRKLSGSSCASPVTSPNAKRDAHFCPVCSDYASGYHYGVWSCEGCKAFFKRSIQGHNDYICPATNQCTIDKNRRKSCQACRLRKCYEVGMVKCGSRRERCGYRIVRRQRSSSEQVHCLSKAKRNGGHAPRVKELLLSTLSPEQLVLTLLEAEPPNVLVSRPSMPFTEASMMMSLTKLADKELVHMIGWAKKIPGFVELSLLDQVRLLESCWMEVLMVGLMWRSIDHPGKLIFAPDLVLDRDEGKCVEGILEIFDMLLATTSRFRELKLQHKEYLCVKAMILLNSSMYPLASANQEAESSRKLTHLLNAVTDALVWVIAKSGISSQQQSVRLANLLMLLSHVRHISNKGMEHLLSMKCKNVVPVYDLLLEMLNAHTLRGYKSSISGSECSSTEDSKNKESSQNLQSQ"
    
    if 'AR' not in receptors:
        receptors['AR'] = "MEVQLGLGRVYPRPPSKTYRGAFQNLFQSVREVIQNPGPRHPEAASAAPPGASLLLLQQQQQQQQQQQQQQQQQQQQQQQETSPRQQQQQQGEDGSPQAHRRGPTGYLVLDEEQQPSQPQSALECHPERGCVPEPGAAVAASKGLPQQLPAPPDEDDSAAPSTLSLLGPTFPGLSSCSADLKDILSEASTMQLLQQQQQEAVSEGSSSGRAREASGAPTSSKDNYLGGTSTISDNAKELCKAVSVSMGLGVEALEHLSPGEQLRGDCMYAPLLGVPPAVRPTPCAPLAECKGSLLDDSAGKSTEDTAEYSPFKGGYTKGLEGESLGCSGSAAAGSSGTLELPSTLSLYKSGALDEAAAYQSRDYYNFPLALAGPPPPPPPPHPHARIKLENPLDYGSAWAAAAAQCRYGDLASLHGAGAAGPGSGSPSAAASSSWHTLFTAEEGQLYGPCGGGGGGGGGGGGGGGGGGGGGGGEAGAVAPYGYTRPPQGLAGQESDFTAPDVWYPGGMVSRVPYPSPTCVKSEMGPWMDSYSGPYGDMRLETARDHVLPIDYYFPPQKTCLICGDEASGCHYGALTCGSCKVFFKRAAEGKQKYLCASRNDCTIDKFRRKNCPSCRLRKCYEAGMTLGARKLKKLGNLKLQEEGEASSTTSPTEETTQKLTVSHIEGYECQPIFLNVLEAIEPGVVCAGHDNNQPDSFAALLSSLNELGERQLVHVVKWAKALPGFRNLHVDDQMAVIQYSWMGLMVFAMGWRSFTNVNSRMLYFAPDLVFNEYRMHKSRMYSQCVRMRHLSQEFGWLQITPQEFLCMKALLLFSIIPVDGLKNQKFFDELRMNYIKELDRIIACKRKNPTSCSRRFYQLTKLLDSVQPIARELHQFTFDLLIKSHMVSVDFPEMMAEIISVQVPKILSGKVKPIYFHTQ"
    
    # Extract PR, ERRg, SHBG from validation files
    data_dir = Path("data/data_set_3")
    
    # ERRg (ERRgamma) from 1S9P-DES
    errg_file = data_dir / "1S9P-DES_Validation_Affinities.tsv"
    if errg_file.exists():
        df = pd.read_csv(errg_file, sep='\t', nrows=1)
        if 'BindingDB Target Chain  Sequence' in df.columns:
            seq = df['BindingDB Target Chain  Sequence'].iloc[0]
            if pd.notna(seq) and seq:
                receptors['ERRg'] = seq
    
    # SHBG from 1F5F-DHT
    shbg_file = data_dir / "1F5F-DHT_Validation_Affinities.tsv"
    if shbg_file.exists():
        df = pd.read_csv(shbg_file, sep='\t', nrows=1)
        if 'BindingDB Target Chain  Sequence' in df.columns:
            seq = df['BindingDB Target Chain  Sequence'].iloc[0]
            if pd.notna(seq) and seq:
                receptors['SHBG'] = seq
    
    # PR from 1ZUC-T98
    pr_file = data_dir / "1ZUC-T98_Validation_Affinities.tsv"
    if pr_file.exists():
        df = pd.read_csv(pr_file, sep='\t', nrows=1)
        if 'BindingDB Target Chain  Sequence' in df.columns:
            seq = df['BindingDB Target Chain  Sequence'].iloc[0]
            if pd.notna(seq) and seq:
                receptors['PR'] = seq
    
    return receptors

def main():
    parser = argparse.ArgumentParser(description="Create test dataset with 9 drugs × 6 receptors")
    parser.add_argument("--output_dir", type=Path, default=Path("outputs/test_dataset_9drugs_6receptors"),
                       help="Output directory for test dataset")
    parser.add_argument("--protein_dir", type=Path, default=Path("outputs/protein_step"),
                       help="Directory for protein embeddings")
    parser.add_argument("--ligand_dir", type=Path, default=Path("outputs/ligand_step"),
                       help="Directory for ligand graphs")
    
    args = parser.parse_args()
    
    # Create output directories
    args.output_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 80)
    print("CREATING TEST DATASET: 9 DRUGS × 6 RECEPTORS")
    print("=" * 80)
    
    # Get drugs and receptors
    print("\nLoading drugs and receptors...")
    drugs = get_9_drugs()
    receptors = get_6_receptors()
    
    print(f"  Drugs: {len(drugs)}")
    for drug_name in drugs.keys():
        print(f"    - {drug_name}")
    
    print(f"\n  Receptors: {len(receptors)}")
    for receptor_name in receptors.keys():
        print(f"    - {receptor_name}")
    
    # Generate hashes
    print("\nGenerating hashes...")
    drug_hashes = {name: compute_smiles_hash(smiles) for name, smiles in drugs.items()}
    receptor_hashes = {name: compute_sequence_hash(seq, ESM2_MODEL_NAME) for name, seq in receptors.items()}
    
    # Generate protein embeddings
    print("\nGenerating protein embeddings...")
    protein_manifest = []
    
    for receptor_name, seq in receptors.items():
        seq_hash = receptor_hashes[receptor_name]
        
        # Check if embedding already exists (try multiple locations)
        embedding_path = args.protein_dir / "cache" / "prot" / f"{seq_hash}.npz"
        if not embedding_path.exists():
            embedding_path = Path("outputs/protein_step/cache/prot") / f"{seq_hash}.npz"
        
        if not embedding_path.exists():
            # Generate embedding
            print(f"  Generating embedding for {receptor_name}...")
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
                    print(f"    Saved to {embedding_path}")
            except Exception as e:
                print(f"    Error: {e}")
                continue
        
        if embedding_path.exists():
            protein_manifest.append({
                'receptor_name': receptor_name,
                'seq_hash': seq_hash,
                'sequence': seq,
                'embedding_path': str(embedding_path)
            })
    
    protein_manifest_df = pd.DataFrame(protein_manifest)
    print(f"  Generated {len(protein_manifest_df)} protein embeddings")
    
    # Generate ligand graphs
    print("\nGenerating ligand graphs...")
    ligand_manifest = []
    
    for drug_name, smiles in drugs.items():
        smiles_hash = drug_hashes[drug_name]
        
        # Check if graph already exists (try multiple locations)
        graph_path = args.ligand_dir / "cache" / "lig" / f"{smiles_hash}.pt"
        if not graph_path.exists():
            graph_path = Path("outputs/ligand_step/cache/lig") / f"{smiles_hash}.pt"
        
        if not graph_path.exists():
            # Generate graph
            print(f"  Generating graph for {drug_name}...")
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
                    torch.save({'data': graph_data, 'metadata': metadata, 'qc_flag': qc_flag}, graph_path)
                    print(f"    Saved to {graph_path}")
            except Exception as e:
                print(f"    Error: {e}")
                continue
        
        if graph_path.exists():
            ligand_manifest.append({
                'drug_name': drug_name,
                'smiles_hash': smiles_hash,
                'smiles': smiles,
                'graph_path': str(graph_path)
            })
    
    ligand_manifest_df = pd.DataFrame(ligand_manifest)
    print(f"  Generated {len(ligand_manifest_df)} ligand graphs")
    
    # Create test samples (all combinations)
    print("\nCreating test samples...")
    test_samples = []
    
    for drug_name, smiles_hash in drug_hashes.items():
        for receptor_name, seq_hash in receptor_hashes.items():
            # Check if both embedding and graph exist
            if seq_hash in protein_manifest_df['seq_hash'].values and \
               smiles_hash in ligand_manifest_df['smiles_hash'].values:
                test_samples.append({
                    'drug_name': drug_name,
                    'receptor_name': receptor_name,
                    'smiles_hash': smiles_hash,
                    'seq_hash': seq_hash
                })
    
    test_samples_df = pd.DataFrame(test_samples)
    print(f"  Created {len(test_samples_df)} test samples (9 drugs × 6 receptors = 54)")
    
    # Save outputs
    print("\nSaving outputs...")
    test_samples_df.to_parquet(args.output_dir / "test_samples.parquet", index=False)
    protein_manifest_df.to_parquet(args.output_dir / "protein_manifest.parquet", index=False)
    ligand_manifest_df.to_parquet(args.output_dir / "ligand_manifest.parquet", index=False)
    
    # Save summary
    summary = {
        'total_samples': len(test_samples_df),
        'drugs': list(drugs.keys()),
        'receptors': list(receptors.keys()),
        'combinations': len(test_samples_df)
    }
    
    with open(args.output_dir / "summary.json", 'w') as f:
        json.dump(summary, f, indent=2)
    
    # Create a CSV for easy viewing
    test_samples_df.to_csv(args.output_dir / "test_samples.csv", index=False)
    
    print("\n" + "=" * 80)
    print("TEST DATASET CREATION COMPLETE")
    print("=" * 80)
    print(f"\nSummary:")
    print(f"  Total test samples: {summary['total_samples']}")
    print(f"  Drugs: {len(summary['drugs'])}")
    print(f"  Receptors: {len(summary['receptors'])}")
    print(f"  Combinations: {summary['combinations']}")
    print(f"\nOutput directory: {args.output_dir}")
    print(f"\nTest samples saved to: {args.output_dir / 'test_samples.csv'}")

if __name__ == "__main__":
    main()

