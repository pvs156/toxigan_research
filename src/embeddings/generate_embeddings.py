"""
Generate drug embeddings from SMILES using pre-trained or simple GNN encoder.
"""
from __future__ import annotations
import pandas as pd
import torch
from torch_geometric.data import Batch
from pathlib import Path
import numpy as np

from .smiles_to_graph import smiles_to_graph
from .gnn_model import DrugGNNEncoder, SimpleDrugEncoder
from ..io.file_paths import SMILES, MODELS, REPORTS, ensure_dirs

GNN_MODEL_PATH = MODELS / "gnn_drug_encoder.pt"
DRUG_EMBEDDINGS_PATH = MODELS / "drug_embeddings.parquet"
GNN_SUMMARY_PATH = REPORTS / "gnn_summary.md"

def generate_embeddings(use_pretrained=False, embed_dim=128, device=None):
    """
    Generate embeddings for all drugs in smiles_drugs.csv.
    
    Args:
        use_pretrained: Whether to use pre-trained GNN (if False, uses simple encoder)
        embed_dim: Embedding dimension
        device: torch device
    
    Returns:
        DataFrame with drug names and embeddings
    """
    ensure_dirs()
    
    if device is None:
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}\n")
    
    # Load SMILES data
    print("Loading SMILES data...")
    df = pd.read_csv(SMILES)
    print(f"Loaded {len(df)} drugs")
    print(f"Drugs: {df['drug'].tolist()}\n")
    
    # Convert SMILES to graphs
    print("Converting SMILES to graphs...")
    graphs = []
    valid_drugs = []
    
    for idx, row in df.iterrows():
        drug = row['drug']
        smiles = row['smiles']
        
        graph = smiles_to_graph(smiles)
        if graph is not None:
            graphs.append(graph)
            valid_drugs.append(drug)
            print(f"  [{drug}] {graph.num_nodes} atoms, {graph.edge_index.shape[1]} edges")
        else:
            print(f"  [{drug}] FAILED to parse SMILES")
    
    if len(graphs) == 0:
        raise ValueError("No valid graphs generated from SMILES")
    
    print(f"\nSuccessfully converted {len(graphs)}/{len(df)} drugs")
    
    # Get input dimension from first graph
    input_dim = graphs[0].x.shape[1]
    print(f"Node feature dimension: {input_dim}")
    
    # Initialize model
    print(f"\nInitializing {'pre-trained' if use_pretrained else 'simple'} encoder...")
    
    if use_pretrained and GNN_MODEL_PATH.exists():
        # Load pre-trained model
        model = DrugGNNEncoder(input_dim=input_dim, embed_dim=embed_dim)
        model.load_state_dict(torch.load(GNN_MODEL_PATH, map_location=device))
        print(f"Loaded pre-trained model: {model.get_num_params():,} parameters")
    else:
        # Use simple encoder (no training required)
        if use_pretrained:
            print("  Pre-trained model not found, using simple encoder instead")
        model = SimpleDrugEncoder(embed_dim=embed_dim)
        print(f"Using simple encoder (no training)")
    
    model = model.to(device)
    model.eval()
    
    # Generate embeddings
    print("\nGenerating embeddings...")
    embeddings = []
    
    with torch.no_grad():
        for i, graph in enumerate(graphs):
            # Move graph to device
            graph = graph.to(device)
            
            # Create batch (single graph)
            batch = Batch.from_data_list([graph])
            
            # Generate embedding
            emb = model(batch.x, batch.edge_index, batch.batch)
            embeddings.append(emb.cpu().numpy().flatten())
            
            print(f"  [{valid_drugs[i]}] Embedding shape: {emb.shape}, L2 norm: {emb.norm().item():.4f}")
    
    embeddings = np.array(embeddings)
    print(f"\nGenerated embeddings shape: {embeddings.shape}")
    
    # Create DataFrame
    embed_cols = [f"embed_{i}" for i in range(embed_dim)]
    result_df = pd.DataFrame(embeddings, columns=embed_cols)
    result_df.insert(0, 'drug', valid_drugs)
    
    # Save embeddings
    result_df.to_parquet(DRUG_EMBEDDINGS_PATH, index=False)
    print(f"\nSaved embeddings -> {DRUG_EMBEDDINGS_PATH}")
    
    # Calculate statistics
    stats = calculate_embedding_stats(result_df)
    
    # Generate report
    generate_report(result_df, stats, use_pretrained, input_dim)
    print(f"Saved report -> {GNN_SUMMARY_PATH}")
    
    return result_df, stats

def calculate_embedding_stats(df):
    """Calculate statistics for embeddings."""
    embed_cols = [c for c in df.columns if c.startswith('embed_')]
    embeddings = df[embed_cols].values
    
    # L2 norms
    norms = np.linalg.norm(embeddings, axis=1)
    
    # Pairwise cosine similarities
    from sklearn.metrics.pairwise import cosine_similarity
    similarities = cosine_similarity(embeddings)
    
    # Remove diagonal (self-similarity)
    n = len(similarities)
    mask = ~np.eye(n, dtype=bool)
    pairwise_sims = similarities[mask]
    
    stats = {
        'num_drugs': len(df),
        'embed_dim': len(embed_cols),
        'mean_norm': float(norms.mean()),
        'std_norm': float(norms.std()),
        'min_norm': float(norms.min()),
        'max_norm': float(norms.max()),
        'mean_similarity': float(pairwise_sims.mean()),
        'std_similarity': float(pairwise_sims.std()),
        'min_similarity': float(pairwise_sims.min()),
        'max_similarity': float(pairwise_sims.max()),
        'similarity_matrix': similarities,
        'drug_names': df['drug'].tolist()
    }
    
    return stats

def generate_report(df, stats, use_pretrained, input_dim):
    """Generate markdown report."""
    with open(GNN_SUMMARY_PATH, 'w') as f:
        f.write("# Drug GNN Embedding Report\n\n")
        
        f.write("## Configuration\n\n")
        f.write(f"- Encoder type: {'Pre-trained GNN' if use_pretrained else 'Simple statistics-based'}\n")
        f.write(f"- Number of drugs: {stats['num_drugs']}\n")
        f.write(f"- Embedding dimension: {stats['embed_dim']}\n")
        f.write(f"- Node feature dimension: {input_dim}\n\n")
        
        f.write("## Drug List\n\n")
        for drug in stats['drug_names']:
            f.write(f"- {drug}\n")
        f.write("\n")
        
        f.write("## Embedding Statistics\n\n")
        f.write(f"- Mean L2 norm: {stats['mean_norm']:.4f}\n")
        f.write(f"- Std L2 norm: {stats['std_norm']:.4f}\n")
        f.write(f"- L2 norm range: [{stats['min_norm']:.4f}, {stats['max_norm']:.4f}]\n\n")
        
        f.write("## Pairwise Similarity (Cosine)\n\n")
        f.write(f"- Mean similarity: {stats['mean_similarity']:.4f}\n")
        f.write(f"- Std similarity: {stats['std_similarity']:.4f}\n")
        f.write(f"- Similarity range: [{stats['min_similarity']:.4f}, {stats['max_similarity']:.4f}]\n\n")
        
        f.write("### Similarity Matrix\n\n")
        f.write("```\n")
        f.write("        ")
        for drug in stats['drug_names']:
            f.write(f"{drug[:8]:>8s} ")
        f.write("\n")
        
        sim_matrix = stats['similarity_matrix']
        for i, drug in enumerate(stats['drug_names']):
            f.write(f"{drug[:8]:8s} ")
            for j in range(len(stats['drug_names'])):
                f.write(f"{sim_matrix[i, j]:7.4f}  ")
            f.write("\n")
        f.write("```\n\n")
        
        f.write("## Validation\n\n")
        if stats['mean_norm'] > 0.8 and stats['mean_norm'] < 1.2:
            f.write("- [OK] L2 norms are reasonable (near 1.0 due to normalization)\n")
        else:
            f.write("- [WARNING] L2 norms deviate from expected range\n")
        
        if stats['std_norm'] < 0.1:
            f.write("- [OK] L2 norms are consistent across drugs\n")
        else:
            f.write("- [WARNING] High variance in L2 norms\n")
        
        if stats['min_similarity'] < stats['max_similarity']:
            f.write("- [OK] Embeddings show structural variation between drugs\n")
        else:
            f.write("- [WARNING] All embeddings are too similar\n")
        
        f.write("\n## Notes\n\n")
        if not use_pretrained:
            f.write("- Using simple statistics-based encoder (no GNN training)\n")
            f.write("- For better embeddings, consider training a GNN on a larger chemical dataset\n")
            f.write("- Alternatively, use pre-trained molecular embeddings (e.g., ChemBERTa)\n")
        
        f.write("\n## Next Steps\n\n")
        f.write("1. Merge these embeddings with pairwise protein features\n")
        f.write("2. Retrain HormoNet with combined features\n")
        f.write("3. Evaluate improvement in prediction performance\n")

if __name__ == "__main__":
    # Generate embeddings
    df, stats = generate_embeddings(use_pretrained=False, embed_dim=128)
    
    print("\n" + "="*60)
    print("Embedding Generation Complete!")
    print("="*60)
    
    print(f"\nGenerated embeddings for {len(df)} drugs")
    print(f"Embedding dimension: {stats['embed_dim']}")
    print(f"Mean L2 norm: {stats['mean_norm']:.4f}")
    print(f"Mean pairwise similarity: {stats['mean_similarity']:.4f}")
    
    print(f"\nOutputs:")
    print(f"  - Embeddings: {DRUG_EMBEDDINGS_PATH}")
    print(f"  - Report: {GNN_SUMMARY_PATH}")

