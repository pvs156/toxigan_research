"""
Convert SMILES strings to PyTorch Geometric graph representations.
"""
import torch
from torch_geometric.data import Data
from rdkit import Chem

from .utils_mol import get_atom_features, get_bond_features, validate_smiles

def smiles_to_graph(smiles, add_self_loops=True):
    """
    Convert a SMILES string to a PyTorch Geometric Data object.
    
    Args:
        smiles: SMILES string representation of a molecule
        add_self_loops: Whether to add self-loops to the graph
    
    Returns:
        torch_geometric.data.Data object with:
            - x: node features (num_atoms, num_atom_features)
            - edge_index: graph connectivity (2, num_edges)
            - edge_attr: edge features (num_edges, num_edge_features) [optional]
            - smiles: original SMILES string
    
    Returns None if SMILES parsing fails.
    """
    # Parse SMILES
    mol = validate_smiles(smiles)
    if mol is None:
        return None
    
    # Extract node features
    node_features = []
    for atom in mol.GetAtoms():
        node_features.append(get_atom_features(atom))
    
    if len(node_features) == 0:
        return None
    
    x = torch.stack(node_features)
    
    # Extract edges (bonds)
    edge_indices = []
    edge_features = []
    
    for bond in mol.GetBonds():
        i = bond.GetBeginAtomIdx()
        j = bond.GetEndAtomIdx()
        
        # Add both directions (undirected graph)
        edge_indices.append([i, j])
        edge_indices.append([j, i])
        
        # Bond features (same for both directions)
        bond_feat = get_bond_features(bond)
        edge_features.append(bond_feat)
        edge_features.append(bond_feat)
    
    # Convert to tensors
    if len(edge_indices) > 0:
        edge_index = torch.tensor(edge_indices, dtype=torch.long).t().contiguous()
        edge_attr = torch.stack(edge_features)
    else:
        # Single atom molecule (no bonds)
        edge_index = torch.empty((2, 0), dtype=torch.long)
        edge_attr = torch.empty((0, edge_features[0].shape[0]), dtype=torch.float) if edge_features else None
    
    # Add self-loops if requested
    if add_self_loops and mol.GetNumAtoms() > 0:
        num_nodes = mol.GetNumAtoms()
        self_loop_indices = torch.arange(num_nodes, dtype=torch.long).repeat(2, 1)
        edge_index = torch.cat([edge_index, self_loop_indices], dim=1)
        
        # Add dummy edge features for self-loops if edge features exist
        if edge_attr is not None:
            self_loop_attr = torch.zeros((num_nodes, edge_attr.shape[1]), dtype=torch.float)
            edge_attr = torch.cat([edge_attr, self_loop_attr], dim=0)
    
    # Create PyTorch Geometric Data object
    data = Data(
        x=x,
        edge_index=edge_index,
        edge_attr=edge_attr,
        smiles=smiles,
        num_nodes=mol.GetNumAtoms()
    )
    
    return data

def batch_smiles_to_graphs(smiles_list, verbose=True):
    """
    Convert a list of SMILES to graph objects.
    
    Args:
        smiles_list: List of SMILES strings
        verbose: Print progress
    
    Returns:
        List of Data objects (None for failed conversions)
    """
    graphs = []
    failed = []
    
    for i, smiles in enumerate(smiles_list):
        graph = smiles_to_graph(smiles)
        graphs.append(graph)
        
        if graph is None:
            failed.append((i, smiles))
        elif verbose:
            print(f"[{i+1}/{len(smiles_list)}] Converted: {smiles[:50]}... "
                  f"({graph.num_nodes} atoms, {graph.edge_index.shape[1]} edges)")
    
    if failed and verbose:
        print(f"\nFailed to convert {len(failed)} SMILES:")
        for idx, smiles in failed:
            print(f"  [{idx}] {smiles}")
    
    return graphs

if __name__ == "__main__":
    # Test with NSAIDs
    test_smiles = [
        ("ASPIRIN", "CC(=O)Oc1ccccc1C(=O)O"),
        ("CELECOXIB", "Cc1ccc(-c2cc(C(F)(F)F)nn2-c2ccc(S(N)(=O)=O)cc2)cc1"),
        ("DICLOFENAC", "O=C(O)Cc1ccccc1Nc1c(Cl)cccc1Cl"),
        ("IBUPROFEN", "CC(C)Cc1ccc(C(C)C(=O)O)cc1"),
        ("NAPROXEN", "COc1ccc2cc([C@H](C)C(=O)O)ccc2c1"),
    ]
    
    print("Testing SMILES to Graph Conversion\n" + "="*50)
    
    for name, smiles in test_smiles:
        print(f"\n{name}:")
        graph = smiles_to_graph(smiles)
        
        if graph:
            print(f"  Nodes: {graph.num_nodes}")
            print(f"  Edges: {graph.edge_index.shape[1]}")
            print(f"  Node features: {graph.x.shape}")
            if graph.edge_attr is not None:
                print(f"  Edge features: {graph.edge_attr.shape}")
        else:
            print("  [FAILED]")




















