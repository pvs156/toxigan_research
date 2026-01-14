# Drug GNN Embedding Report

## Configuration

- Encoder type: Simple statistics-based
- Number of drugs: 5
- Embedding dimension: 128
- Node feature dimension: 21

## Drug List

- ASPIRIN
- CELECOXIB
- DICLOFENAC
- IBUPROFEN
- NAPROXEN

## Embedding Statistics

- Mean L2 norm: 1.0000
- Std L2 norm: 0.0000
- L2 norm range: [1.0000, 1.0000]

## Pairwise Similarity (Cosine)

- Mean similarity: 0.9883
- Std similarity: 0.0091
- Similarity range: [0.9710, 0.9992]

### Similarity Matrix

```
         ASPIRIN CELECOXI DICLOFEN IBUPROFE NAPROXEN 
ASPIRIN   1.0000   0.9710   0.9904   0.9928   0.9956  
CELECOXI  0.9710   1.0000   0.9858   0.9777   0.9786  
DICLOFEN  0.9904   0.9858   1.0000   0.9952   0.9965  
IBUPROFE  0.9928   0.9777   0.9952   1.0000   0.9992  
NAPROXEN  0.9956   0.9786   0.9965   0.9992   1.0000  
```

## Validation

- [OK] L2 norms are reasonable (near 1.0 due to normalization)
- [OK] L2 norms are consistent across drugs
- [OK] Embeddings show structural variation between drugs

## Notes

- Using simple statistics-based encoder (no GNN training)
- For better embeddings, consider training a GNN on a larger chemical dataset
- Alternatively, use pre-trained molecular embeddings (e.g., ChemBERTa)

## Next Steps

1. Merge these embeddings with pairwise protein features
2. Retrain HormoNet with combined features
3. Evaluate improvement in prediction performance
