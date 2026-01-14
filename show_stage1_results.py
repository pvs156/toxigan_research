#!/usr/bin/env python3
"""
Show Stage 1 Protein Feature Extraction Results
"""

import pandas as pd
import json
import numpy as np
from pathlib import Path

def main():
    print('=== STAGE 1: PROTEIN FEATURE EXTRACTION SUMMARY ===')
    print()

    # Load and show protein manifest
    protein_manifest = pd.read_parquet('outputs/protein_step/protein_manifest.parquet')
    print('PROTEIN MANIFEST:')
    print(f'  Total unique proteins: {len(protein_manifest)}')
    print(f'  Columns: {list(protein_manifest.columns)}')
    print()
    print('Sample protein info:')
    print(protein_manifest.head(2)[['seq_hash', 'length', 'model_name', 'embedding_dim']].to_string())
    print()

    # Load and show QC report
    with open('outputs/protein_step/qc_report.json', 'r') as f:
        qc_report = json.load(f)

    print('QUALITY CONTROL REPORT:')
    print(f'  Stage: {qc_report["stage"]}')
    print(f'  Timestamp: {qc_report["timestamp"]}')
    print('  Statistics:')
    for key, value in qc_report['statistics'].items():
        print(f'    {key}: {value}')
    print()

    # Show pair index info
    pair_index = pd.read_parquet('outputs/protein_step/pair_index.parquet')
    print('PAIR INDEX:')
    print(f'  Total records: {len(pair_index)}')
    print(f'  Columns: {list(pair_index.columns)}')
    print()
    print('Sample mappings:')
    print(pair_index.head(3)[['source_file', 'row_index', 'seq_hash', 'qc_flag']].to_string())
    print()

    # Show embedding file info
    cache_dir = Path('outputs/protein_step/cache/prot')
    embedding_files = list(cache_dir.glob('*.npz'))
    print('CACHED EMBEDDINGS:')
    print(f'  Number of embedding files: {len(embedding_files)}')
    print(f'  Cache directory: {cache_dir}')
    
    if embedding_files:
        # Load one embedding to show structure
        sample_file = embedding_files[0]
        sample_data = np.load(sample_file)
        print(f'  Sample embedding file: {sample_file.name}')
        print(f'  Embedding shape: {sample_data["embedding"].shape}')
        print(f'  Embedding keys: {list(sample_data.keys())}')
    print()

    # Show sequence length distribution
    print('SEQUENCE LENGTH DISTRIBUTION:')
    lengths = protein_manifest['length']
    print(f'  Min length: {lengths.min()} amino acids')
    print(f'  Max length: {lengths.max()} amino acids')
    print(f'  Mean length: {lengths.mean():.1f} amino acids')
    print(f'  Median length: {lengths.median():.1f} amino acids')

if __name__ == '__main__':
    main()
