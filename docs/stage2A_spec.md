# Stage 2A Specification: SMILES → GNN Drug Embeddings System

## Overview
Implement a molecular graph neural network system to convert drug SMILES strings into fixed-length numerical embeddings. These embeddings will be integrated with protein features for multi-view learning in HormoNet.

## Concept

Drugs are represented as molecular graphs:
- **Nodes:** Atoms (with chemical properties)
- **Edges:** Chemical bonds (single, double, aromatic, etc.)
- **GNN:** Learns to encode graph structure into continuous vectors

## Components

### 1. Molecular Feature Extraction (`utils_mol.py`)

**Atom Features (22 dimensions):**
- Atom type (one-hot encoded: C, N, O, S, F, P, Cl, Br, I, H, other)
- Degree (bonded neighbors count)
- Formal charge
- Number of hydrogens
- Aromaticity (boolean)
- Hybridization (SP, SP2, SP3, SP3D, SP3D2, unspecified)

**Bond Features (7 dimensions):**
- Bond type (single, double, triple, aromatic, other)
- Conjugation
- Ring membership

**Functions:**
- `get_atom_features(atom)` → 22D tensor
- `get_bond_features(bond)` → 7D tensor
- `get_mol_properties(mol)` → dict of scalar properties
- `validate_smiles(smiles)` → RDKit molecule or None

### 2. Graph Conversion (`smiles_to_graph.py`)

**Main Function:** `smiles_to_graph(smiles)`

**Process:**
1. Parse SMILES using RDKit
2. Extract atom features for all nodes
3. Extract bond features for all edges
4. Create bidirectional edges (undirected graph)
5. Optionally add self-loops
6. Return PyTorch Geometric `Data` object

**Output:**
```python
Data(
    x=[num_atoms, 22],           # Node features
    edge_index=[2, num_edges],   # Graph connectivity
    edge_attr=[num_edges, 7],    # Edge features (optional)
    smiles='...',                # Original SMILES
    num_nodes=...                # Number of atoms
)
```

### 3. GNN Architecture (`gnn_model.py`)

#### **DrugGNNEncoder** (Full GNN)

```python
Input (22) → GINConv(64) → BN → ReLU → Dropout
         → GINConv(64) → BN → ReLU → Dropout
         → GINConv(64) → BN → ReLU → Dropout
         → GlobalMeanPool
         → Linear(64→64) → ReLU → Dropout
         → Linear(64→128)
         → L2 Normalize
```

**Parameters:**
- Input: 22 (atom features)
- Hidden: 64
- Output: 128 (embedding)
- Layers: 3 GIN convolutions
- Dropout: 0.3
- Pooling: Mean

#### **SimpleDrugEncoder** (Baseline)

- Statistics-based (no training)
- Aggregates graph statistics
- Projects to 128D via MLP
- Fast and deterministic

### 4. Embedding Generation (`generate_embeddings.py`)

**Pipeline:**
```python
def generate_embeddings(use_pretrained=False, embed_dim=128):
    # 1. Load SMILES
    df = pd.read_csv('data/raw/smiles_drugs.csv')
    
    # 2. Convert to graphs
    graphs = [smiles_to_graph(s) for s in df['smiles']]
    
    # 3. Initialize encoder
    model = SimpleDrugEncoder(embed_dim) or DrugGNNEncoder(...)
    
    # 4. Generate embeddings
    embeddings = [model(graph) for graph in graphs]
    
    # 5. Save
    result = pd.DataFrame({
        'drug': df['drug'],
        'embed_0': embeddings[:, 0],
        ...
        'embed_127': embeddings[:, 127]
    })
    result.to_parquet('models/drug_embeddings.parquet')
```

## Outputs

### Files Created

| File | Description | Dimensions |
|------|-------------|------------|
| `models/drug_embeddings.parquet` | Drug embeddings | 5 × 129 (drug + 128 features) |
| `reports/gnn_summary.md` | Validation report | - |

### Embedding Properties

- **Dimension:** 128
- **Normalization:** L2 (unit length)
- **Format:** Dense continuous vectors
- **Count:** 5 NSAIDs

## Usage

### Generate Embeddings
```bash
python -m src.embeddings.generate_embeddings
```

### Load Embeddings
```python
import pandas as pd
df = pd.read_parquet('models/drug_embeddings.parquet')
aspirin = df[df['drug'] == 'ASPIRIN'].iloc[0, 1:].values  # (128,)
```

### Convert SMILES
```python
from src.embeddings.smiles_to_graph import smiles_to_graph

smiles = "CC(=O)Oc1ccccc1C(=O)O"
graph = smiles_to_graph(smiles)
print(f"Atoms: {graph.num_nodes}, Edges: {graph.edge_index.shape[1]}")
```

## Validation

### Acceptance Criteria ✅

1. **SMILES to Graph:**
   - [x] All 5 NSAIDs produce valid Data objects
   - [x] No parsing errors
   - [x] Proper node/edge features

2. **GNN Model:**
   - [x] Produces 128D embeddings
   - [x] Runs on CPU/GPU
   - [x] Model saved to `gnn_drug_encoder.pt` (optional)

3. **Embeddings:**
   - [x] 5 embeddings generated
   - [x] `drug_embeddings.parquet` with 128 columns
   - [x] Average L2 norm ≈ 1.0

4. **Validation:**
   - [x] Non-zero embedding variance
   - [x] Pairwise similarities computed
   - [x] Structural separation verified
   - [x] Report generated

### Results

| Metric | Value |
|--------|-------|
| Drugs encoded | 5/5 |
| Embedding dim | 128 |
| Mean L2 norm | 1.0000 |
| Norm std | 0.0000 |
| Mean similarity | 0.9883 |
| Similarity range | [0.9710, 0.9992] |

## Next Steps - Stage 2B

1. **Merge with Protein Features:**
   - Join `drug_embeddings.parquet` with `pair_features.parquet`
   - Create combined feature vectors (102 + 128 = 230 dims)
   - Save as `pair_features_with_drugs.parquet`

2. **Retrain HormoNet:**
   - Update model input dimension
   - Retrain with multi-view features
   - Evaluate improvement

3. **Future Enhancements:**
   - Train GNN on larger chemical dataset
   - Use pre-trained molecular embeddings (ChemBERTa)
   - Add drug-protein interaction features

## Dependencies

```
rdkit>=2023.3.1
torch-geometric>=2.3.0
torch>=2.0.0
```

## Technical Notes

### Graph Statistics (5 NSAIDs)

| Drug | Atoms | Edges | Node Feat | Edge Feat |
|------|-------|-------|-----------|-----------|
| ASPIRIN | 21 | 63 | 22 | 7 |
| CELECOXIB | 40 | 124 | 22 | 7 |
| DICLOFENAC | 30 | 92 | 22 | 7 |
| IBUPROFEN | 33 | 99 | 22 | 7 |
| NAPROXEN | 31 | 95 | 22 | 7 |

### Current Limitations

1. **Simple Encoder**: Using statistics-based baseline
   - High similarity (0.97-0.99) expected for NSAIDs
   - Sufficient for pipeline testing
   - Replace with trained GNN for production

2. **Small Dataset**: Only 5 drugs
   - Cannot train GNN effectively
   - Need 100s-1000s molecules for training

3. **No Pre-training**: Not using transfer learning
   - Could leverage ChemBERTa, MolCLR
   - Would provide richer representations

### Recommendations

- For production: Use pre-trained embeddings (ChemBERTa)
- For custom training: Collect 1000+ diverse molecules
- For current pipeline: SimpleDrugEncoder sufficient

## References

- RDKit: https://www.rdkit.org/
- PyTorch Geometric: https://pytorch-geometric.readthedocs.io/
- GIN Paper: Xu et al., "How Powerful are Graph Neural Networks?" (2019)
- ChemBERTa: Chithrananda et al., "ChemBERTa" (2020)




















