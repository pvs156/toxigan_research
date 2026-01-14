#!/usr/bin/env python3
"""Check receptor counts in test dataset."""
import pandas as pd

df = pd.read_csv('outputs/test_dataset_9drugs_6receptors/test_samples.csv')
print('Test Dataset Receptors:')
for rec in sorted(df['receptor_name'].unique()):
    count = len(df[df['receptor_name'] == rec])
    print(f'  {rec}: {count} samples')







