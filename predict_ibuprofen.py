#!/usr/bin/env python3
"""
Ibuprofen Binding Affinity Prediction
"""

import sys
sys.path.append('src')
import pandas as pd
import hashlib
import torch
from pathlib import Path
from simple_model import SimpleBindingModel
from run_training import ImprovedBindingModel
from config import ESM2_EMBEDDING_DIM
import numpy as np

def main():
    # Load trained model
    device = 'cpu'
    model_path = Path('outputs/models/best_model.pt')
    checkpoint = torch.load(model_path, map_location=device, weights_only=False)

    # Create model
    if 'config' in checkpoint and checkpoint['config'].get('model_type') == 'ImprovedBindingModel':
        model = ImprovedBindingModel(
            protein_dim=ESM2_EMBEDDING_DIM,
            ligand_hidden=64,
            protein_hidden=128,
            fusion_hidden=128,
            dropout=0.2
        ).to(device)
        print('Using ImprovedBindingModel')
    else:
        model = SimpleBindingModel(protein_input_dim=ESM2_EMBEDDING_DIM).to(device)
        print('Using SimpleBindingModel')

    model.load_state_dict(checkpoint['model_state_dict'])
    model.eval()

    # Load manifests
    protein_manifest = pd.read_parquet('outputs/protein_step/protein_manifest.parquet')
    ligand_manifest = pd.read_parquet('outputs/ligand_step/ligand_manifest_with_ibuprofen.parquet')

    # Load ibuprofen test data
    ibuprofen_df = pd.read_csv('ibuprofen_test_dir/ibuprofen_final_test.tsv', sep='\t')

    print('IBUPROFEN BINDING AFFINITY PREDICTIONS')
    print('=' * 50)

    predictions = []

    for i, row in ibuprofen_df.iterrows():
        smiles = row['Ligand SMILES']
        sequence = row['BindingDB Target Chain Sequence 1']
        target_name = row['Target Name']
        
        # Generate hashes
        smiles_hash = hashlib.sha1(smiles.encode()).hexdigest()
        seq_hash = hashlib.sha1(sequence.encode()).hexdigest()
        
        # Find in manifests
        ligand_match = ligand_manifest[ligand_manifest['smiles_hash'] == smiles_hash]
        protein_match = protein_manifest[protein_manifest['seq_hash'] == seq_hash]
        
        if len(ligand_match) > 0 and len(protein_match) > 0:
            # Load ligand graph
            graph_path = ligand_match.iloc[0]['graph_path']
            ligand_data = torch.load(graph_path, weights_only=False)
            ligand_graph = ligand_data['data']
            
            # Load protein embedding
            embedding_path = protein_match.iloc[0]['embedding_path']
            protein_data = np.load(embedding_path)
            protein_vector = torch.tensor(protein_data['embedding'], dtype=torch.float).unsqueeze(0)
            
            # Create batch for single sample
            from torch_geometric.data import Batch
            ligand_batch = Batch.from_data_list([ligand_graph])
            
            # Predict
            with torch.no_grad():
                pred_pAff = model(ligand_batch, protein_vector).item()
            
            pred_ki_nm = 10**(9 - pred_pAff)
            
            predictions.append({
                'Drug': 'Ibuprofen',
                'Target': target_name,
                'Predicted_pAff': pred_pAff,
                'Predicted_Ki_nM': pred_ki_nm,
                'Representation': ligand_match.iloc[0]['representation_type']
            })
            
            print(f'Target {i+1}: {target_name}')
            print(f'  Predicted pAff: {pred_pAff:.2f}')
            print(f'  Predicted Ki: {pred_ki_nm:.1f} nM')
            print(f'  Representation: {ligand_match.iloc[0]["representation_type"]}')
            print()
        else:
            print(f'Missing data for target {i+1}')

    # Save results
    results_df = pd.DataFrame(predictions)
    results_df.to_csv('ibuprofen_predictions.csv', index=False)

    print('Ibuprofen predictions saved to: ibuprofen_predictions.csv')
    if len(results_df) > 0:
        avg_paff = results_df['Predicted_pAff'].mean()
        avg_ki = results_df['Predicted_Ki_nM'].mean()
        print(f'Average predicted pAff: {avg_paff:.2f}')
        print(f'Average predicted Ki: {avg_ki:.1f} nM')
        
        print('\nIBUPROFEN BINDING PREDICTIONS SUMMARY:')
        print(results_df.to_string(index=False))

if __name__ == '__main__':
    main()
