"""
HormoNet baseline model architecture.
"""
import torch
import torch.nn as nn

class HormoNetBaseline(nn.Module):
    """
    Baseline neural network for hormone-drug interaction prediction.
    
    Architecture:
    - Input: pairwise features (default 102 = 51 receptor + 51 target)
    - Hidden layers: 128 -> 64 with ReLU and Dropout
    - Output: single sigmoid probability
    """
    
    def __init__(self, input_dim=102):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, 128),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, x):
        """
        Forward pass.
        
        Args:
            x: Input tensor of shape (batch_size, input_dim)
        
        Returns:
            Output tensor of shape (batch_size, 1) with sigmoid probabilities
        """
        return self.net(x)

if __name__ == "__main__":
    # Test model instantiation
    model = HormoNetBaseline(input_dim=102)
    print(f"Model architecture:\n{model}")
    
    # Test forward pass
    batch_size = 4
    input_dim = 102
    x = torch.randn(batch_size, input_dim)
    y = model(x)
    print(f"\nTest forward pass:")
    print(f"  Input shape: {x.shape}")
    print(f"  Output shape: {y.shape}")
    print(f"  Output values: {y.squeeze().detach().numpy()}")
    
    # Count parameters
    n_params = sum(p.numel() for p in model.parameters())
    print(f"\nTotal parameters: {n_params:,}")




















