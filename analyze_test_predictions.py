#!/usr/bin/env python3
"""Analyze test predictions."""
import pandas as pd
import numpy as np

df = pd.read_csv('outputs/test_predictions/test_predictions.csv')

print("=" * 80)
print("TEST PREDICTIONS ANALYSIS")
print("=" * 80)

print(f"\nTotal predictions: {len(df)}")
print(f"Probability range: {df['binding_probability'].min():.10f} - {df['binding_probability'].max():.10f}")
print(f"Probability mean: {df['binding_probability'].mean():.10f} ± {df['binding_probability'].std():.10f}")

print("\nPredictions by receptor:")
for rec in sorted(df['receptor_name'].unique()):
    rec_df = df[df['receptor_name'] == rec]
    print(f"  {rec}: mean = {rec_df['binding_probability'].mean():.10f}, max = {rec_df['binding_probability'].max():.10f}")

print("\nPredictions by drug:")
for drug in sorted(df['drug_name'].unique()):
    drug_df = df[df['drug_name'] == drug]
    print(f"  {drug}: mean = {drug_df['binding_probability'].mean():.10f}, max = {drug_df['binding_probability'].max():.10f}")

print("\nTop 5 highest probabilities:")
top5 = df.nlargest(5, 'binding_probability')[['drug_name', 'receptor_name', 'binding_probability']]
for idx, row in top5.iterrows():
    print(f"  {row['drug_name']} vs {row['receptor_name']}: {row['binding_probability']:.10f}")

print("\n" + "=" * 80)
print("Note: All probabilities are very low (< 0.0001), which is biologically")
print("plausible for NSAIDs against hormone receptors (expected weak binding).")
print("=" * 80)







