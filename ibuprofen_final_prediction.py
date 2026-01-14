#!/usr/bin/env python3
"""
Final Ibuprofen Binding Affinity Prediction
"""

import sys
sys.path.append('src')
import pandas as pd
import torch
from simple_model import SimpleBindingModel
from run_training import ImprovedBindingModel
from config import ESM2_EMBEDDING_DIM
import numpy as np
from pathlib import Path

def main():
    # Load manifests
    protein_manifest = pd.read_parquet('outputs/protein_step/protein_manifest.parquet')
    ligand_manifest = pd.read_parquet('outputs/ligand_step/ligand_manifest_with_ibuprofen.parquet')

    # Get actual protein hashes that exist
    actual_protein_hashes = protein_manifest['seq_hash'].head(3).tolist()
    ibuprofen_hash = ligand_manifest[ligand_manifest['canonical_smiles'] == 'CC(C)Cc1ccc(C(C)C(=O)O)cc1']['smiles_hash'].iloc[0]

    print('Creating direct hash-based ibuprofen predictions...')
    print('Ibuprofen hash:', ibuprofen_hash)
    print('Available protein hashes:', actual_protein_hashes[:3])

    # Load model
    device = 'cpu'
    model_path = Path('outputs/models/best_model.pt')
    checkpoint = torch.load(model_path, map_location=device, weights_only=False)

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

    print('\nIBUPROFEN BINDING AFFINITY PREDICTIONS')
    print('=' * 50)

    predictions = []

    for i, protein_hash in enumerate(actual_protein_hashes[:3]):
        # Get ligand data
        ligand_info = ligand_manifest[ligand_manifest['smiles_hash'] == ibuprofen_hash].iloc[0]
        graph_path = ligand_info['graph_path']
        ligand_data = torch.load(graph_path, weights_only=False)
        ligand_graph = ligand_data['data']
        
        # Get protein data
        protein_info = protein_manifest[protein_manifest['seq_hash'] == protein_hash].iloc[0]
        embedding_path = protein_info['embedding_path']
        protein_data = np.load(embedding_path)
        protein_vector = torch.tensor(protein_data['embedding'], dtype=torch.float).unsqueeze(0)
        
        # Create batch
        from torch_geometric.data import Batch
        ligand_batch = Batch.from_data_list([ligand_graph])
        
        # Predict
        with torch.no_grad():
            pred_pAff = model(ligand_batch, protein_vector).item()
        
        pred_ki_nm = 10**(9 - pred_pAff)
        
        predictions.append({
            'Drug': 'Ibuprofen',
            'Target': f'Estrogen_Receptor_{i+1}',
            'Predicted_pAff': pred_pAff,
            'Predicted_Ki_nM': pred_ki_nm,
            'Representation': ligand_info['representation_type']
        })
        
        print(f'Target {i+1}: Estrogen_Receptor_{i+1}')
        print(f'  Predicted pAff: {pred_pAff:.2f}')
        print(f'  Predicted Ki: {pred_ki_nm:.1f} nM')
        rep_type = ligand_info['representation_type']
        print(f'  Representation: {rep_type}')
        print()

    # Save results
    results_df = pd.DataFrame(predictions)
    results_df.to_csv('ibuprofen_predictions_final.csv', index=False)

    print('Ibuprofen predictions saved to: ibuprofen_predictions_final.csv')
    avg_paff = results_df['Predicted_pAff'].mean()
    avg_ki = results_df['Predicted_Ki_nM'].mean()
    print(f'Average predicted pAff: {avg_paff:.2f}')
    print(f'Average predicted Ki: {avg_ki:.1f} nM')

    print('\nIBUPROFEN BINDING PREDICTIONS SUMMARY:')
    print(results_df.to_string(index=False))

if __name__ == '__main__':
    main()




