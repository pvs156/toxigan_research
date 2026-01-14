#!/usr/bin/env python3
"""
Show Stage 2 Ligand Feature Extraction Results
"""

import pandas as pd
import json
from pathlib import Path

def main():
    print('=== STAGE 2: LIGAND FEATURE EXTRACTION SUMMARY ===')
    print()

    # Load ligand manifest
    ligand_manifest = pd.read_parquet('outputs/ligand_step/ligand_manifest.parquet')
    print('LIGAND MANIFEST:')
    print(f'  Total unique molecules: {len(ligand_manifest)}')
    print(f'  Columns: {list(ligand_manifest.columns)}')
    print()

    # Show sample molecules
    print('Sample molecules:')
    sample_cols = ['smiles_hash', 'canonical_smiles', 'num_atoms', 'num_bonds', 'molecular_weight', 'representation_type', 'qc_flag']
    print(ligand_manifest.head(3)[sample_cols].to_string())
    print()

    # Load QC report
    with open('outputs/ligand_step/qc_report.json', 'r') as f:
        qc_report = json.load(f)

    print('QUALITY CONTROL REPORT:')
    print(f'  Stage: {qc_report["stage"]}')
    print('  Statistics:')
    for key, value in qc_report['statistics'].items():
        print(f'    {key}: {value}')
    print()

    # Show representation types
    print('REPRESENTATION TYPE DISTRIBUTION:')
    rep_counts = ligand_manifest['representation_type'].value_counts()
    for rep_type, count in rep_counts.items():
        print(f'  {rep_type}: {count}')
    print()

    # Show QC flag distribution
    print('QC FLAG DISTRIBUTION:')
    qc_counts = ligand_manifest['qc_flag'].value_counts()
    for qc_flag, count in qc_counts.items():
        print(f'  {qc_flag}: {count}')
    print()

    # Show molecular properties
    print('MOLECULAR PROPERTIES:')
    print(f'  Atoms - Min: {ligand_manifest["num_atoms"].min()}, Max: {ligand_manifest["num_atoms"].max()}, Mean: {ligand_manifest["num_atoms"].mean():.1f}')
    print(f'  Bonds - Min: {ligand_manifest["num_bonds"].min()}, Max: {ligand_manifest["num_bonds"].max()}, Mean: {ligand_manifest["num_bonds"].mean():.1f}')
    print(f'  MW - Min: {ligand_manifest["molecular_weight"].min():.1f}, Max: {ligand_manifest["molecular_weight"].max():.1f}, Mean: {ligand_manifest["molecular_weight"].mean():.1f}')
    print()

    # Show cache info
    cache_dir = Path('outputs/ligand_step/cache/lig')
    graph_files = list(cache_dir.glob('*.pt'))
    print('CACHED MOLECULAR GRAPHS:')
    print(f'  Number of graph files: {len(graph_files)}')
    print(f'  Cache directory: {cache_dir}')
    if graph_files:
        print(f'  Sample file: {graph_files[0].name}')

if __name__ == '__main__':
    main()



