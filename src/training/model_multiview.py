"""
Multi-view HormoNet model architecture for combined protein + drug features.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F

class HormoNetMultiView(nn.Module):
    """
    Multi-view neural network for hormone-drug interaction prediction.
    
    Handles combined features from:
    - Receptor protein (51 dims)
    - Target protein (51 dims)  
    - Drug molecular graph (128 dims)
    
    Total input: 230 dimensions
    """
    
    def __init__(self, input_dim=230, hidden_dims=[256, 128, 64], dropout=0.3):
        """
        Args:
            input_dim: Total feature dimension (receptor + target + drug)
            hidden_dims: List of hidden layer dimensions
            dropout: Dropout rate
        """
        super().__init__()
        
        self.input_dim = input_dim
        self.hidden_dims = hidden_dims
        self.dropout = dropout
        
        # Build network layers
        layers = []
        prev_dim = input_dim
        
        for hidden_dim in hidden_dims:
            layers.extend([
                nn.Linear(prev_dim, hidden_dim),
                nn.ReLU(),
                nn.Dropout(dropout)
            ])
            prev_dim = hidden_dim
        
        # Output layer
        layers.extend([
            nn.Linear(prev_dim, 1),
            nn.Sigmoid()
        ])
        
        self.network = nn.Sequential(*layers)
    
    def forward(self, x):
        """
        Forward pass.
        
        Args:
            x: Input tensor (batch_size, input_dim)
        
        Returns:
            Output tensor (batch_size, 1) with sigmoid probabilities
        """
        return self.network(x)
    
    def get_num_params(self):
        """Return number of trainable parameters."""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)


class HormoNetMultiViewDeeper(nn.Module):
    """
    Deeper multi-view model with separate pathways for different modalities.
    """
    
    def __init__(self, rec_dim=51, tar_dim=51, drug_dim=128, 
                 shared_dim=128, hidden_dim=64, dropout=0.3):
        """
        Args:
            rec_dim: Receptor feature dimension
            tar_dim: Target feature dimension
            drug_dim: Drug embedding dimension
            shared_dim: Dimension after modality-specific encoders
            hidden_dim: Hidden layer dimension
            dropout: Dropout rate
        """
        super().__init__()
        
        # Separate encoders for each modality
        self.receptor_encoder = nn.Sequential(
            nn.Linear(rec_dim, shared_dim),
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        self.target_encoder = nn.Sequential(
            nn.Linear(tar_dim, shared_dim),
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        self.drug_encoder = nn.Sequential(
            nn.Linear(drug_dim, shared_dim),
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        # Fusion and prediction layers
        fusion_dim = shared_dim * 3
        self.fusion = nn.Sequential(
            nn.Linear(fusion_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, 1),
            nn.Sigmoid()
        )
    
    def forward(self, x):
        """
        Forward pass with modality-specific encoders.
        
        Args:
            x: Input tensor (batch_size, rec_dim + tar_dim + drug_dim)
        
        Returns:
            Output tensor (batch_size, 1)
        """
        # Split input into modalities (assumes ordered: receptor, target, drug)
        rec_x = x[:, :51]
        tar_x = x[:, 51:102]
        drug_x = x[:, 102:]
        
        # Encode each modality
        rec_emb = self.receptor_encoder(rec_x)
        tar_emb = self.target_encoder(tar_x)
        drug_emb = self.drug_encoder(drug_x)
        
        # Concatenate and fuse
        combined = torch.cat([rec_emb, tar_emb, drug_emb], dim=1)
        output = self.fusion(combined)
        
        return output
    
    def get_num_params(self):
        """Return number of trainable parameters."""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)


if __name__ == "__main__":
    # Test models
    print("Testing HormoNetMultiView\n" + "="*50)
    
    model = HormoNetMultiView(input_dim=230, hidden_dims=[256, 128, 64])
    print(f"Model created: {model.get_num_params():,} parameters")
    
    # Test forward pass
    batch_size = 4
    x = torch.randn(batch_size, 230)
    
    model.eval()
    with torch.no_grad():
        y = model(x)
    
    print(f"\nInput shape: {x.shape}")
    print(f"Output shape: {y.shape}")
    print(f"Output values: {y.squeeze().numpy()}")
    
    print("\n" + "="*50)
    print("Testing HormoNetMultiViewDeeper")
    
    model_deeper = HormoNetMultiViewDeeper(rec_dim=51, tar_dim=51, drug_dim=128)
    print(f"Model created: {model_deeper.get_num_params():,} parameters")
    
    with torch.no_grad():
        y_deeper = model_deeper(x)
    
    print(f"\nInput shape: {x.shape}")
    print(f"Output shape: {y_deeper.shape}")
    print(f"Output values: {y_deeper.squeeze().numpy()}")




















