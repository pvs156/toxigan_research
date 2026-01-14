# Clear Explanation: What Happened and Why

## Introduction

This document explains in simple terms what we did, why our results changed, what went wrong, how we can fix it, and what we should do next. I'll use full sentences and clear explanations, not just keywords.

---

## Part 1: What We Did

### The Original Successful Model

Before we started the data augmentation work, we had a model that was working well. This model was trained on 1,516 samples of drug-receptor interactions. The model used 230 different features to make predictions. These features included 102 protein features (51 features describing the receptor protein and 51 features describing the target protein) plus 128 drug features (describing the molecular structure of the drug). The model was trained using real biological interaction data from two databases called BioGRID and DrugBank. These databases contain information about known protein-protein interactions and drug-target interactions that have been validated by scientists.

When we tested this original model, it achieved 87.28% accuracy and an AUC score of 0.9551. The AUC score tells us how well the model can distinguish between binding and non-binding interactions. An AUC of 0.9551 means the model is very good at this task. More importantly, this model was learning real biological patterns because it was trained on validated interaction data.

### What We Changed

We decided to improve the model by adding more training data. We found 503 additional samples in validation files that had real binding affinity measurements. We also used a machine learning technique called Random Forest to predict binding affinities for the 1,516 existing samples that didn't have this information. We then integrated data from another database called BindingDB_NSAID. After combining all these sources, we ended up with 2,281 training samples, which is about 50% more data than we had before.

We trained a new model on this larger dataset. When we tested it, we saw that it achieved 96.37% accuracy and an AUC score of 0.9773. These numbers look better than the original model, so it seems like we improved things. However, there's a problem that we didn't notice at first.

---

## Part 2: Why the Results Are Actually Worse (Despite Better Numbers)

### The Problem with High Accuracy Numbers

Even though the new model shows higher accuracy and AUC scores, the results are actually worse in terms of biological correctness. Here's why this happened.

The original model was using 230 features total. This included 102 protein features and 128 drug features. The drug features are very important because they describe the molecular structure of the drug, which directly affects how the drug binds to receptors. However, when we created the augmented dataset, we forgot to include the drug features. The new dataset only has 162 features: 81 receptor features and 81 target features, but zero drug features.

This is a major problem because the model can't learn about drug-receptor interactions without information about the drugs themselves. It's like trying to predict whether a key will fit a lock without knowing anything about the key's shape. The model can only learn about protein-protein interactions, but it can't learn how different drugs interact with different receptors.

### Why the Numbers Look Better

You might wonder why the accuracy and AUC scores are higher if the model is actually worse. This happens because the model is learning a different, simpler pattern. Instead of learning complex biological interactions between drugs and receptors, the model is learning to recognize patterns based on the pAff threshold we used to create labels.

We created labels by saying that any sample with a pAff value greater than 5.0 is a binding interaction, and anything else is non-binding. This creates an artificial separation in the data. The model learns this threshold pattern very well, which gives us high accuracy. However, this doesn't mean the model understands real biology. It's like a student who memorizes the answers to a test without understanding the material.

### The Labeling Problem

There's another issue with how we created the labels. The original model used real biological interaction data from BioGRID and DrugBank. These are databases where scientists have experimentally verified that certain proteins interact with each other or that certain drugs bind to certain targets. This is high-quality, validated data.

In the new model, we created labels based on predicted pAff values. We used a Random Forest model to predict pAff for samples that didn't have real measurements. These predictions might not be accurate. Even if they are somewhat accurate, using a simple threshold (pAff > 5.0) to create binary labels loses a lot of information. Real biological interactions are more complex than a simple threshold can capture.

### The Model Architecture Mismatch

There's also a technical problem. The model architecture we're using was designed to work with 230 features. However, the augmented dataset only has 162 features. This mismatch means the model isn't working as intended. It's like trying to use a 230-key piano to play music written for a 162-key piano. The model might still work, but it's not using its full potential and might be learning the wrong patterns.

---

## Part 3: What We Missed

### Missing Drug Features

The biggest thing we missed is that we removed all the drug features from the dataset. When we combined data from different sources, we didn't merge in the drug embeddings that describe the molecular structure of each drug. This means the model has no information about what the drugs look like at a molecular level. Since drug-receptor binding depends heavily on the molecular structure of the drug, this is a critical missing piece of information.

### Wrong Labeling Strategy

We also missed that using a pAff threshold is not as good as using real biological interaction data. Real interactions from BioGRID and DrugBank have been validated by experiments. Predicted pAff values, especially when converted to binary labels using a threshold, are less reliable. We should have either kept using the real interaction data or found a better way to combine it with the pAff information.

### Model Architecture Issues

We missed that the model architecture needs to match the input data. The model was designed for 230 features, but we're giving it 162 features. This mismatch can cause the model to learn incorrect patterns or to not use its capacity effectively.

### Not Validating Biological Correctness

We also missed that high accuracy numbers don't necessarily mean the model is making biologically correct predictions. We should have validated the predictions against known biological interactions to make sure the model is learning real patterns, not just memorizing the training data or learning artificial patterns from the threshold.

---

## Part 4: How We Can Fix It

### Fix Number 1: Restore Drug Features

The first and most important fix is to add the drug features back into the dataset. We need to load the drug embeddings that describe the molecular structure of each drug and merge them with the augmented dataset. This will give us back the 128 drug features we're missing. Once we do this, we'll have 162 protein features plus 128 drug features, which equals 290 total features.

Alternatively, we could normalize the protein features back to 51 receptor features and 51 target features, which would give us 51 + 51 + 128 = 230 features total. This would match the original model architecture exactly.

### Fix Number 2: Use Better Labels

We should improve how we create labels. The best approach would be to use real biological interaction data from BioGRID and DrugBank wherever it's available. For samples that don't have real interaction data, we could use the pAff predictions, but we should be more careful about how we convert them to binary labels. We might want to use a more sophisticated approach that considers the confidence of the pAff prediction or combines multiple sources of information.

### Fix Number 3: Fix the Model Architecture

We need to make sure the model architecture matches the input data. If we restore the drug features and end up with 290 features, we need to update the model to accept 290 features as input. If we normalize back to 230 features, we can use the original model architecture. Either way, the input dimension must match what the model expects.

### Fix Number 4: Validate the Results

After we fix the model, we need to validate that it's making biologically correct predictions, not just achieving high accuracy numbers. We should compare the model's predictions with known biological interactions from external databases. We should also check that the model is learning meaningful patterns about drug-receptor interactions, not just memorizing the training data.

---

## Part 5: What's Next

### Immediate Actions

The first thing we need to do is restore the drug features. This is the most critical fix because without drug information, the model can't learn about drug-receptor interactions. We should create a script that loads the drug embeddings and merges them with the augmented dataset.

Next, we need to fix the model architecture to match the number of features we'll have after adding the drug features. If we end up with 290 features, we need to update the model. If we normalize to 230 features, we can use the original architecture.

Then, we should improve the labeling strategy. We should prioritize real biological interaction data and use pAff predictions more carefully, perhaps as a secondary source of information rather than the primary labeling method.

### Retraining the Model

Once we've fixed the features and labels, we need to retrain the model. This time, the model will have access to drug information, so it should be able to learn about drug-receptor interactions. We should use the same training procedure as before, but now with the correct features and better labels.

### Validation and Testing

After retraining, we need to thoroughly validate the model. We should test it on a held-out test set and compare the predictions with known biological interactions. We should also check that the model is making sense biologically. For example, if the model predicts that a certain drug binds strongly to a receptor, we should verify whether this makes sense based on what we know about the drug's structure and the receptor's binding site.

### Long-Term Improvements

In the long term, we should consider several improvements. We could use more sophisticated feature engineering, such as using full ESM-2 protein embeddings instead of reduced features, or using graph neural networks to process the molecular structure of drugs. We could also improve the pAff prediction model to make it more accurate. We could explore using attention mechanisms in the neural network to help the model focus on the most important features. We could also consider using a regression task to predict exact pAff values instead of just binary binding predictions.

---

## Summary

To summarize everything in simple terms: We tried to improve our model by adding more training data, but in the process, we accidentally removed the drug features that describe the molecular structure of drugs. We also changed from using real biological interaction data to using predicted binding affinities with a simple threshold. Even though the new model shows higher accuracy numbers, it's actually worse because it can't learn about drug-receptor interactions without drug information, and it's learning artificial patterns from the threshold rather than real biological patterns.

To fix this, we need to restore the drug features, fix the model architecture to match the input data, use better labels that prioritize real biological interactions, and validate that the model is making biologically correct predictions. Once we do these things, we can retrain the model and it should perform better both in terms of accuracy numbers and biological correctness.

The key lesson is that high accuracy numbers don't always mean a good model. We need to make sure the model has the right information (drug features), is learning from the right data (real biological interactions), and is making predictions that make biological sense. Only then can we trust that the model will work well for real-world applications.


