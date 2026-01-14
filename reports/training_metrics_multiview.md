# HormoNet Multi-View Training Report

## Configuration

- Epochs: 30
- Batch size: 32
- Learning rate: 0.001
- Device: cpu
- Input dimensions: 230 (51 receptor + 51 target + 128 drug)
- Model parameters: 100,353
- Architecture: Multi-view (protein + drug embeddings)

## Training Data

- Train samples: 1061
- Validation samples: 227
- Features: 230
  - Receptor features: 51
  - Target features: 51
  - Drug embeddings: 128

## Final Metrics

- Best validation AUC: 0.5878
- Final train loss: 0.6679
- Final train accuracy: 0.5815
- Final train AUC: 0.6148
- Final val loss: 0.6987
- Final val accuracy: 0.5683
- Final val AUC: 0.5478

## Training History

| Epoch | Train Loss | Train Acc | Train AUC | Val Loss | Val Acc | Val AUC |
|-------|-----------|-----------|-----------|----------|---------|----------|
|  1 | 0.6951 | 0.5033 | 0.5013 | 0.6894 | 0.5639 | 0.5616 |
|  2 | 0.6942 | 0.5438 | 0.5298 | 0.6884 | 0.5683 | 0.5723 |
|  3 | 0.6947 | 0.5052 | 0.5223 | 0.6890 | 0.5330 | 0.5725 |
|  4 | 0.6918 | 0.5240 | 0.5394 | 0.6897 | 0.5330 | 0.5600 |
|  5 | 0.6951 | 0.5165 | 0.5260 | 0.6885 | 0.5463 | 0.5676 |
|  6 | 0.6890 | 0.5438 | 0.5531 | 0.6858 | 0.5595 | 0.5780 |
|  7 | 0.6883 | 0.5353 | 0.5545 | 0.6885 | 0.5198 | 0.5595 |
|  8 | 0.6921 | 0.5231 | 0.5351 | 0.6855 | 0.5683 | 0.5698 |
|  9 | 0.6892 | 0.5240 | 0.5472 | 0.6909 | 0.4978 | 0.5257 |
| 10 | 0.6852 | 0.5533 | 0.5655 | 0.6875 | 0.5286 | 0.5449 |
| 11 | 0.6865 | 0.5297 | 0.5547 | 0.6842 | 0.5463 | 0.5828 |
| 12 | 0.6838 | 0.5438 | 0.5601 | 0.6925 | 0.5330 | 0.5436 |
| 13 | 0.6861 | 0.5438 | 0.5522 | 0.6839 | 0.5330 | 0.5776 |
| 14 | 0.6810 | 0.5693 | 0.5754 | 0.6837 | 0.5639 | 0.5594 |
| 15 | 0.6822 | 0.5542 | 0.5777 | 0.6805 | 0.5551 | 0.5623 |
| 16 | 0.6770 | 0.5740 | 0.5883 | 0.6940 | 0.5595 | 0.5541 |
| 17 | 0.6770 | 0.5664 | 0.6019 | 0.7112 | 0.5110 | 0.5201 |
| 18 | 0.6885 | 0.5391 | 0.5560 | 0.6844 | 0.5419 | 0.5878 |
| 19 | 0.6784 | 0.5551 | 0.5769 | 0.6893 | 0.5286 | 0.5607 |
| 20 | 0.6777 | 0.5580 | 0.5839 | 0.6925 | 0.5639 | 0.5634 |
| 21 | 0.6762 | 0.5730 | 0.5954 | 0.6901 | 0.5727 | 0.5779 |
| 22 | 0.6734 | 0.5702 | 0.6174 | 0.6889 | 0.5947 | 0.5583 |
| 23 | 0.6720 | 0.5693 | 0.6050 | 0.6928 | 0.5551 | 0.5476 |
| 24 | 0.6709 | 0.5853 | 0.6039 | 0.6975 | 0.5286 | 0.5465 |
| 25 | 0.6771 | 0.5768 | 0.6040 | 0.7026 | 0.5419 | 0.5431 |
| 26 | 0.6720 | 0.5655 | 0.6070 | 0.6991 | 0.5242 | 0.5327 |
| 27 | 0.6699 | 0.5787 | 0.6122 | 0.6911 | 0.5727 | 0.5414 |
| 28 | 0.6659 | 0.5740 | 0.6178 | 0.6945 | 0.5419 | 0.5453 |
| 29 | 0.6605 | 0.5900 | 0.6341 | 0.7020 | 0.5771 | 0.5480 |
| 30 | 0.6679 | 0.5815 | 0.6148 | 0.6987 | 0.5683 | 0.5478 |

## Notes

- Using synthetic binary labels for baseline testing
- Multi-view model combines protein and drug features
- Expected accuracy ~50% due to random labels
- Replace with real interaction labels for production

## Test Set Evaluation

- Test samples: 228
- Accuracy: 0.4518
- Precision: 0.3962
- Recall: 0.1842
- F1 Score: 0.2515
- AUC: 0.4449

### Confusion Matrix

```
                Predicted
              Neg    Pos
True  Neg      82     32
      Pos      93     21
```

Confusion matrix plot: `confusion_matrix_multiview.png`

## Model Comparison

Compare with baseline protein-only model:
- Baseline input: 102 features (protein only)
- Multi-view input: 230 features (protein + drug)
- Expected improvement with real labels
