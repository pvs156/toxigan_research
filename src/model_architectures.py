"""
Model architectures for drug-receptor binding prediction.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import SchNet, DimeNetPlusPlus, global_mean_pool, global_max_pool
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

class SchNetEncoder(nn.Module):
    """SchNet-based molecular encoder."""
    
    def __init__(self, hidden_channels: int = 128, num_filters: int = 128, 
                 num_interactions: int = 6, num_gaussians: int = 50, cutoff: float = 10.0):
        super().__init__()
        
        self.schnet = SchNet(
            hidden_channels=hidden_channels,
            num_filters=num_filters,
            num_interactions=num_interactions,
            num_gaussians=num_gaussians,
            cutoff=cutoff
        )
        
    def forward(self, batch):
        # SchNet expects z (atomic numbers), pos (coordinates), batch
        x = self.schnet(batch.z, batch.pos, batch.batch)
        
        # Global pooling
        graph_repr = global_mean_pool(x, batch.batch)
        
        return graph_repr

class DimeNetEncoder(nn.Module):
    """DimeNet++ based molecular encoder."""
    
    def __init__(self, hidden_channels: int = 128, out_channels: int = 128,
                 num_blocks: int = 4, int_emb_size: int = 64, basis_emb_size: int = 8,
                 out_emb_channels: int = 256, num_spherical: int = 7, num_radial: int = 6,
                 cutoff: float = 5.0, envelope_exponent: int = 5):
        super().__init__()
        
        self.dimenet = DimeNetPlusPlus(
            hidden_channels=hidden_channels,
            out_channels=out_channels,
            num_blocks=num_blocks,
            int_emb_size=int_emb_size,
            basis_emb_size=basis_emb_size,
            out_emb_channels=out_emb_channels,
            num_spherical=num_spherical,
            num_radial=num_radial,
            cutoff=cutoff,
            envelope_exponent=envelope_exponent
        )
        
    def forward(self, batch):
        # DimeNet++ expects z, pos, batch
        x = self.dimenet(batch.z, batch.pos, batch.batch)
        
        # Global pooling (DimeNet++ already does some pooling, but we ensure consistency)
        if x.dim() > 1 and x.size(0) != batch.batch.max().item() + 1:
            graph_repr = global_mean_pool(x, batch.batch)
        else:
            graph_repr = x
            
        return graph_repr

class HybridBindingModel(nn.Module):
    """
    Hybrid model for drug-receptor binding prediction.
    
    Architecture:
    - Ligand: 3D molecular graph -> GNN encoder -> ligand representation
    - Protein: ESM-2 embedding -> MLP -> protein representation  
    - Fusion: concatenation -> regression head -> binding affinity
    """
    
    def __init__(self, gnn_type: str = "schnet", protein_dim: int = ESM2_EMBEDDING_DIM,
                 ligand_hidden: int = 128, protein_hidden: int = 128, 
                 fusion_hidden: int = 256, dropout: float = 0.1):
        super().__init__()
        
        self.gnn_type = gnn_type
        
        # Ligand encoder (GNN)
        if gnn_type.lower() == "schnet":
            self.ligand_encoder = SchNetEncoder(hidden_channels=ligand_hidden)
            ligand_output_dim = ligand_hidden
        elif gnn_type.lower() == "dimenet":
            self.ligand_encoder = DimeNetEncoder(hidden_channels=ligand_hidden, 
                                               out_channels=ligand_hidden)
            ligand_output_dim = ligand_hidden
        else:
            raise ValueError(f"Unknown GNN type: {gnn_type}")
        
        # Protein encoder (MLP)
        self.protein_encoder = ProteinMLP(
            input_dim=protein_dim,
            hidden_dim=protein_hidden * 2,
            output_dim=protein_hidden,
            dropout=dropout
        )
        
        # Fusion and regression head
        fusion_input_dim = ligand_output_dim + protein_hidden
        
        self.fusion_layers = nn.Sequential(
            nn.Linear(fusion_input_dim, fusion_hidden),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(fusion_hidden, fusion_hidden // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(fusion_hidden // 2, 1)  # Single output for pAff
        )
        
    def forward(self, ligand_batch, protein_vectors):
        """
        Forward pass.
        
        Args:
            ligand_batch: PyTorch Geometric batch of molecular graphs
            protein_vectors: Tensor of protein embeddings [batch_size, protein_dim]
            
        Returns:
            Predicted binding affinities [batch_size, 1]
        """
        # Encode ligands
        ligand_repr = self.ligand_encoder(ligand_batch)  # [batch_size, ligand_hidden]
        
        # Encode proteins
        protein_repr = self.protein_encoder(protein_vectors)  # [batch_size, protein_hidden]
        
        # Fusion
        fused = torch.cat([ligand_repr, protein_repr], dim=1)  # [batch_size, fusion_input_dim]
        
        # Regression
        pAff_pred = self.fusion_layers(fused)  # [batch_size, 1]
        
        return pAff_pred.squeeze(-1)  # [batch_size]

class BindingLoss(nn.Module):
    """Custom loss function for binding affinity prediction."""
    
    def __init__(self, loss_type: str = "mse", huber_delta: float = 1.0):
        super().__init__()
        self.loss_type = loss_type.lower()
        self.huber_delta = huber_delta
        
    def forward(self, pred, target):
        if self.loss_type == "mse":
            return F.mse_loss(pred, target)
        elif self.loss_type == "mae":
            return F.l1_loss(pred, target)
        elif self.loss_type == "huber":
            return F.huber_loss(pred, target, delta=self.huber_delta)
        else:
            raise ValueError(f"Unknown loss type: {self.loss_type}")

def create_model(gnn_type: str = "schnet", **kwargs) -> HybridBindingModel:
    """Factory function to create binding prediction model."""
    return HybridBindingModel(gnn_type=gnn_type, **kwargs)
