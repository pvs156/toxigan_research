#!/usr/bin/env python3
"""Analyze BindingDB NSAID dataset."""
import pandas as pd
from pathlib import Path
import glob

data_dir = Path("data/Bindingdb_NSAID")

print("=" * 80)
print("BINDINGDB NSAID DATASET ANALYSIS")
print("=" * 80)

# Get all TSV files
tsv_files = sorted(data_dir.glob("*.tsv"))
print(f"\nFound {len(tsv_files)} TSV files:")
for f in tsv_files:
    print(f"  - {f.name}")

# Analyze each file
all_data = []
file_summaries = []

for tsv_file in tsv_files:
    print(f"\n{'='*80}")
    print(f"Analyzing: {tsv_file.name}")
    print(f"{'='*80}")
    
    try:
        df = pd.read_csv(tsv_file, sep='\t', low_memory=False)
        print(f"  Rows: {len(df)}")
        print(f"  Columns: {len(df.columns)}")
        
        # Check key columns
        key_cols = ['BindingDB Ligand Name', 'Target Name', 'Ki (nM)', 'IC50 (nM)', 
                   'Kd (nM)', 'EC50 (nM)', 'Ligand SMILES', 'BindingDB Target Chain Sequence']
        
        print(f"\n  Key columns present:")
        for col in key_cols:
            if col in df.columns:
                non_null = df[col].notna().sum()
                print(f"    {col}: {non_null}/{len(df)} non-null")
        
        # Get unique drugs
        if 'BindingDB Ligand Name' in df.columns:
            drugs = df['BindingDB Ligand Name'].dropna().unique()
            print(f"\n  Unique drugs: {len(drugs)}")
            for drug in drugs[:5]:  # Show first 5
                print(f"    - {drug}")
            if len(drugs) > 5:
                print(f"    ... and {len(drugs) - 5} more")
        
        # Get unique targets
        if 'Target Name' in df.columns:
            targets = df['Target Name'].dropna().unique()
            print(f"\n  Unique targets: {len(targets)}")
            for target in targets[:10]:  # Show first 10
                print(f"    - {target}")
            if len(targets) > 10:
                print(f"    ... and {len(targets) - 10} more")
        
        # Check binding affinity values
        affinity_cols = ['Ki (nM)', 'IC50 (nM)', 'Kd (nM)', 'EC50 (nM)']
        print(f"\n  Binding affinity values:")
        for col in affinity_cols:
            if col in df.columns:
                non_null = df[col].notna().sum()
                if non_null > 0:
                    # Try to get numeric values
                    numeric_vals = pd.to_numeric(df[col], errors='coerce').dropna()
                    if len(numeric_vals) > 0:
                        print(f"    {col}: {non_null} values, range: {numeric_vals.min():.2f} - {numeric_vals.max():.2f} nM")
                    else:
                        print(f"    {col}: {non_null} values (non-numeric)")
        
        # Check for protein sequences
        if 'BindingDB Target Chain Sequence' in df.columns:
            seqs = df['BindingDB Target Chain Sequence'].dropna()
            print(f"\n  Protein sequences: {len(seqs)} unique sequences")
        
        # Check for SMILES
        if 'Ligand SMILES' in df.columns:
            smiles = df['Ligand SMILES'].dropna()
            print(f"\n  SMILES strings: {len(smiles)} unique")
        
        # Store summary
        file_summaries.append({
            'file': tsv_file.name,
            'rows': len(df),
            'columns': len(df.columns),
            'unique_drugs': len(df['BindingDB Ligand Name'].dropna().unique()) if 'BindingDB Ligand Name' in df.columns else 0,
            'unique_targets': len(df['Target Name'].dropna().unique()) if 'Target Name' in df.columns else 0,
            'ki_values': df['Ki (nM)'].notna().sum() if 'Ki (nM)' in df.columns else 0,
            'ic50_values': df['IC50 (nM)'].notna().sum() if 'IC50 (nM)' in df.columns else 0,
        })
        
        # Store data for combined analysis
        all_data.append(df)
        
    except Exception as e:
        print(f"  ERROR reading file: {e}")

# Combined analysis
if all_data:
    print(f"\n{'='*80}")
    print("COMBINED DATASET SUMMARY")
    print(f"{'='*80}")
    
    combined_df = pd.concat(all_data, ignore_index=True)
    print(f"\nTotal rows across all files: {len(combined_df)}")
    print(f"Total columns: {len(combined_df.columns)}")
    
    # Unique drugs
    if 'BindingDB Ligand Name' in combined_df.columns:
        all_drugs = combined_df['BindingDB Ligand Name'].dropna().unique()
        print(f"\nTotal unique drugs: {len(all_drugs)}")
        print("Drugs:")
        for drug in sorted(all_drugs):
            count = (combined_df['BindingDB Ligand Name'] == drug).sum()
            print(f"  - {drug}: {count} entries")
    
    # Unique targets
    if 'Target Name' in combined_df.columns:
        all_targets = combined_df['Target Name'].dropna().unique()
        print(f"\nTotal unique targets: {len(all_targets)}")
        print(f"Sample targets (first 20):")
        for target in sorted(all_targets)[:20]:
            count = (combined_df['Target Name'] == target).sum()
            print(f"  - {target}: {count} entries")
        if len(all_targets) > 20:
            print(f"  ... and {len(all_targets) - 20} more targets")
    
    # Binding affinity summary
    print(f"\nBinding affinity summary:")
    for col in ['Ki (nM)', 'IC50 (nM)', 'Kd (nM)', 'EC50 (nM)']:
        if col in combined_df.columns:
            non_null = combined_df[col].notna().sum()
            if non_null > 0:
                numeric_vals = pd.to_numeric(combined_df[col], errors='coerce').dropna()
                if len(numeric_vals) > 0:
                    print(f"  {col}: {non_null} values")
                    print(f"    Min: {numeric_vals.min():.2f} nM")
                    print(f"    Max: {numeric_vals.max():.2f} nM")
                    print(f"    Mean: {numeric_vals.mean():.2f} nM")
                    print(f"    Median: {numeric_vals.median():.2f} nM")

print(f"\n{'='*80}")
print("ANALYSIS COMPLETE")
print(f"{'='*80}")






