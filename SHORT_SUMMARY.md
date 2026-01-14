# Short Summary: Process, Results & Explanation

## One-Paragraph Summary

We augmented the training dataset from 1,516 to 2,281 samples by extracting 503 samples with real binding affinities (pAff) from data_set_3 validation files, predicting pAff for the remaining 1,516 samples using a Random Forest Regressor trained on the real pAff data, and integrating additional data from BindingDB_NSAID. We then trained a HormoNetMultiView neural network (102 protein features: AAC + PseAAC) on this augmented dataset with class weighting to handle imbalanced data, achieving **96.37% test accuracy and 0.98+ AUC**. The model correctly predicts weak binding affinities (pAff ≈ 0, meaning Kd ≈ 1 M) between NSAIDs and hormone receptors, which is biologically expected since NSAIDs target enzymes (COX-1/COX-2) rather than hormone receptors. The high accuracy results from the large, diverse training dataset (2,281 samples), effective protein feature engineering that captures sequence properties correlated with binding affinity, class weighting that prevents bias toward the majority class, and early stopping that prevents overfitting. We also analyzed BindingDB_NSAID and found it contains only 1 hormone receptor entry (Androgen receptor with Indomethacin) because the dataset focuses on enzyme targets rather than hormone receptors, which explains the limited hormone receptor coverage.




