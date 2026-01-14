"""
Simple GNN model architectures that don't require torch-cluster.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GCNConv, GATConv, global_mean_pool, global_max_pool, global_add_pool
from torch_geometric.data import Batch

from config import *

class ProteinMLP(nn.Module):
    """Simple MLP for processing protein embeddings."""
    
    def __init__(self, input_dim: int = ESM2_EMBEDDING_DIM, hidden_dim: int = 256, 
                 output_dim: int = 128, dropout: float = 0.1):
        super().__init__()
        
        self.layers = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, output_dim)
        )
        
    def forward(self, x):
        return self.layers(x)

class SimpleGNNEncoder(nn.Module):
    """Simple GNN encoder using GCN layers."""
    
    def __init__(self, hidden_dim: int = 128, num_layers: int = 3, dropout: float = 0.1):
        super().__init__()
        
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        
        # Atom embedding (atomic numbers 1-118)
        self.atom_embedding = nn.Embedding(119, hidden_dim)
        
        # GCN layers
        self.convs = nn.ModuleList()
        self.batch_norms = nn.ModuleList()
        
        for i in range(num_layers):
            conv = GCNConv(hidden_dim, hidden_dim)
            self.convs.append(conv)
            self.batch_norms.append(nn.BatchNorm1d(hidden_dim))
        
        self.dropout = nn.Dropout(dropout)
        
    def forward(self, batch):
        x = self.atom_embedding(batch.z)
        
        for i, (conv, bn) in enumerate(zip(self.convs, self.batch_norms)):
            x = conv(x, batch.edge_index)
            x = bn(x)
            x = F.relu(x)
            if i < len(self.convs) - 1:
                x = self.dropout(x)
        
        # Graph-level representation
        graph_repr = global_mean_pool(x, batch.batch)
        
        return graph_repr

class SimpleBindingModel(nn.Module):
    """Simple hybrid model for binding affinity prediction."""
    
    def __init__(self, protein_dim: int = ESM2_EMBEDDING_DIM, 
                 ligand_hidden: int = 128, protein_hidden: int = 128,
                 fusion_hidden: int = 256, dropout: float = 0.1):
        super().__init__()
        
        # Encoders
        self.ligand_encoder = SimpleGNNEncoder(hidden_dim=ligand_hidden, dropout=dropout)
        self.protein_encoder = ProteinMLP(
            input_dim=protein_dim, 
            hidden_dim=protein_hidden * 2,
            output_dim=protein_hidden, 
            dropout=dropout
        )
        
        # Fusion and prediction
        fusion_input_dim = ligand_hidden + protein_hidden
        self.fusion = nn.Sequential(
            nn.Linear(fusion_input_dim, fusion_hidden),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(fusion_hidden, fusion_hidden // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(fusion_hidden // 2, 1)
        )
        
    def forward(self, ligand_batch, protein_vectors):
        # Encode ligand graphs
        ligand_repr = self.ligand_encoder(ligand_batch)  # [batch_size, ligand_hidden]
        
        # Encode protein vectors
        protein_repr = self.protein_encoder(protein_vectors)  # [batch_size, protein_hidden]
        
        # Concatenate and predict
        combined = torch.cat([ligand_repr, protein_repr], dim=1)
        predictions = self.fusion(combined).squeeze(-1)
        
        return predictions

def create_simple_model(protein_dim: int = ESM2_EMBEDDING_DIM, device: str = 'cpu'):
    """Create a simple binding model."""
    model = SimpleBindingModel(protein_dim=protein_dim)
    model = model.to(device)
    return model

class BindingLoss(nn.Module):
    """MSE loss for binding affinity prediction."""
    
    def __init__(self):
        super().__init__()
        self.mse = nn.MSELoss()
        
    def forward(self, predictions, targets):
        return self.mse(predictions, targets)












