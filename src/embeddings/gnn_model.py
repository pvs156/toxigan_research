"""
Graph Neural Network architecture for drug molecule encoding.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GINConv, global_mean_pool, global_add_pool, global_max_pool

class DrugGNNEncoder(nn.Module):
    """
    GNN-based drug encoder using Graph Isomorphism Network (GIN) layers.
    
    Encodes molecular graphs into fixed-size embedding vectors.
    """
    
    def __init__(self, input_dim=22, hidden_dim=64, embed_dim=128, num_layers=3, dropout=0.3, pool='mean'):
        """
        Args:
            input_dim: Dimension of input node features
            hidden_dim: Hidden layer dimension
            embed_dim: Final embedding dimension
            num_layers: Number of GIN conv layers
            dropout: Dropout rate
            pool: Pooling method ('mean', 'add', 'max')
        """
        super().__init__()
        
        self.num_layers = num_layers
        self.dropout = dropout
        self.pool_method = pool
        
        # GIN convolution layers
        self.convs = nn.ModuleList()
        self.batch_norms = nn.ModuleList()
        
        # First layer
        nn1 = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim)
        )
        self.convs.append(GINConv(nn1))
        self.batch_norms.append(nn.BatchNorm1d(hidden_dim))
        
        # Middle layers
        for _ in range(num_layers - 1):
            nn_layer = nn.Sequential(
                nn.Linear(hidden_dim, hidden_dim),
                nn.ReLU(),
                nn.Linear(hidden_dim, hidden_dim)
            )
            self.convs.append(GINConv(nn_layer))
            self.batch_norms.append(nn.BatchNorm1d(hidden_dim))
        
        # Final projection to embedding space
        self.fc1 = nn.Linear(hidden_dim, hidden_dim)
        self.fc2 = nn.Linear(hidden_dim, embed_dim)
        
        # Pooling function
        if pool == 'mean':
            self.pool = global_mean_pool
        elif pool == 'add':
            self.pool = global_add_pool
        elif pool == 'max':
            self.pool = global_max_pool
        else:
            raise ValueError(f"Unknown pooling method: {pool}")
    
    def forward(self, x, edge_index, batch):
        """
        Forward pass.
        
        Args:
            x: Node features (num_nodes, input_dim)
            edge_index: Graph connectivity (2, num_edges)
            batch: Batch assignment vector (num_nodes,)
        
        Returns:
            Embedding tensor (batch_size, embed_dim)
        """
        # GIN layers
        for i in range(self.num_layers):
            x = self.convs[i](x, edge_index)
            x = self.batch_norms[i](x)
            x = F.relu(x)
            x = F.dropout(x, p=self.dropout, training=self.training)
        
        # Global pooling
        x = self.pool(x, batch)
        
        # MLP projection
        x = F.relu(self.fc1(x))
        x = F.dropout(x, p=self.dropout, training=self.training)
        x = self.fc2(x)
        
        # L2 normalization
        x = F.normalize(x, p=2, dim=1)
        
        return x
    
    def get_num_params(self):
        """Return number of trainable parameters."""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)


class SimpleDrugEncoder(nn.Module):
    """
    Simpler baseline encoder without training - uses graph statistics.
    Useful for quick embeddings without GNN training.
    """
    
    def __init__(self, embed_dim=128):
        super().__init__()
        self.embed_dim = embed_dim
        
        # Simple MLP to project graph statistics to embedding
        self.fc = nn.Sequential(
            nn.Linear(10, 64),  # 10 graph statistics
            nn.ReLU(),
            nn.Linear(64, embed_dim)
        )
    
    def forward(self, x, edge_index, batch):
        """
        Create embedding from graph statistics.
        """
        # Calculate graph-level statistics
        batch_size = batch.max().item() + 1
        embeddings = []
        
        for i in range(batch_size):
            mask = batch == i
            node_feats = x[mask]
            
            # Aggregate statistics
            stats = torch.cat([
                node_feats.mean(dim=0)[:5],  # Mean of first 5 node features
                node_feats.std(dim=0)[:5],   # Std of first 5 node features
            ])
            
            embeddings.append(stats)
        
        embeddings = torch.stack(embeddings)
        embeddings = self.fc(embeddings)
        
        # Normalize
        embeddings = F.normalize(embeddings, p=2, dim=1)
        
        return embeddings


if __name__ == "__main__":
    # Test model instantiation
    print("Testing DrugGNNEncoder\n" + "="*50)
    
    # Create model
    model = DrugGNNEncoder(input_dim=22, hidden_dim=64, embed_dim=128, num_layers=3)
    print(f"Model created: {model.get_num_params():,} parameters")
    
    # Test forward pass with dummy data
    batch_size = 4
    num_nodes_per_graph = 10
    total_nodes = batch_size * num_nodes_per_graph
    
    # Dummy input
    x = torch.randn(total_nodes, 22)
    edge_index = torch.randint(0, total_nodes, (2, total_nodes * 3))
    batch = torch.repeat_interleave(torch.arange(batch_size), num_nodes_per_graph)
    
    # Forward pass
    model.eval()
    with torch.no_grad():
        embeddings = model(x, edge_index, batch)
    
    print(f"\nInput:")
    print(f"  Nodes: {x.shape}")
    print(f"  Edges: {edge_index.shape}")
    print(f"  Batch: {batch.shape}")
    
    print(f"\nOutput:")
    print(f"  Embeddings: {embeddings.shape}")
    print(f"  L2 norms: {embeddings.norm(dim=1)}")
    print(f"  Sample embedding: {embeddings[0, :10]}")
    
    # Test simple encoder
    print("\n" + "="*50)
    print("Testing SimpleDrugEncoder")
    simple_model = SimpleDrugEncoder(embed_dim=128)
    with torch.no_grad():
        simple_embeddings = simple_model(x, edge_index, batch)
    print(f"  Embeddings: {simple_embeddings.shape}")
    print(f"  L2 norms: {simple_embeddings.norm(dim=1)}")




















