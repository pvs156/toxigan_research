#!/usr/bin/env python3
"""Analyze data_set_3 validation affinity files."""

import pandas as pd
import os
from pathlib import Path

# Directory containing the files
data_dir = Path("data/data_set_3")

# Get all TSV files
files = sorted([f for f in os.listdir(data_dir) if f.endswith('.tsv')])

print("=" * 80)
print("DATA_SET_3 ANALYSIS")
print("=" * 80)
print(f"\nTotal files: {len(files)}")

# Analyze each file
summary = []
for f in files:
    file_path = data_dir / f
    try:
        # Read first few rows to understand structure
        df = pd.read_csv(file_path, sep='\t', nrows=5)
        
        # Get full row count
        df_full = pd.read_csv(file_path, sep='\t')
        
        # Extract key information
        pdb_id = f.split('-')[0] if '-' in f else f.split('_')[0]
        ligand_code = f.split('-')[1].split('_')[0] if '-' in f else "Unknown"
        
        # Get unique targets
        if 'Target Name Assigned by Curator or DataSource' in df_full.columns:
            targets = df_full['Target Name Assigned by Curator or DataSource'].unique()
        else:
            targets = ["Unknown"]
        
        # Get binding affinity columns
        affinity_cols = [col for col in df_full.columns 
                         if any(x in col for x in ['Ki', 'IC50', 'Kd', 'EC50']) 
                         and 'PubChem' not in col and 'KEGG' not in col]
        
        # Count non-null affinity values
        affinity_counts = {}
        for col in affinity_cols:
            non_null = df_full[col].notna().sum()
            if non_null > 0:
                affinity_counts[col] = non_null
        
        summary.append({
            'file': f,
            'pdb_id': pdb_id,
            'ligand_code': ligand_code,
            'total_rows': len(df_full),
            'columns': len(df_full.columns),
            'targets': targets[0] if len(targets) > 0 else "Unknown",
            'affinity_columns': list(affinity_counts.keys()),
            'affinity_counts': affinity_counts
        })
        
    except Exception as e:
        print(f"Error reading {f}: {e}")

# Print summary
print("\n" + "=" * 80)
print("FILE SUMMARY")
print("=" * 80)

for item in summary:
    print(f"\n{item['file']}")
    print(f"  PDB ID: {item['pdb_id']}")
    print(f"  Ligand Code: {item['ligand_code']}")
    print(f"  Total Rows: {item['total_rows']}")
    print(f"  Columns: {item['columns']}")
    print(f"  Target: {item['targets']}")
    print(f"  Affinity Columns: {', '.join(item['affinity_columns'])}")
    for col, count in item['affinity_counts'].items():
        print(f"    - {col}: {count} values")

# Overall statistics
print("\n" + "=" * 80)
print("OVERALL STATISTICS")
print("=" * 80)

total_rows = sum(item['total_rows'] for item in summary)
unique_targets = set(item['targets'] for item in summary)
all_affinity_cols = set()
for item in summary:
    all_affinity_cols.update(item['affinity_columns'])

print(f"\nTotal Files: {len(summary)}")
print(f"Total Rows: {total_rows}")
print(f"Unique Targets: {len(unique_targets)}")
print(f"  {', '.join(sorted(unique_targets))}")
print(f"Affinity Types: {', '.join(sorted(all_affinity_cols))}")

# Sample data from first file
print("\n" + "=" * 80)
print("SAMPLE DATA (First File)")
print("=" * 80)

if summary:
    first_file = summary[0]['file']
    df_sample = pd.read_csv(data_dir / first_file, sep='\t', nrows=3)
    
    print(f"\nFile: {first_file}")
    print(f"\nKey Columns:")
    key_cols = ['Ligand SMILES', 'BindingDB Ligand Name', 'Target Name Assigned by Curator or DataSource',
                'Ki (nM)', 'IC50 (nM)', 'Kd (nM)', 'EC50 (nM)']
    
    for col in key_cols:
        if col in df_sample.columns:
            print(f"  {col}: {df_sample[col].iloc[0] if len(df_sample) > 0 else 'N/A'}")

print("\n" + "=" * 80)
print("ANALYSIS COMPLETE")
print("=" * 80)

