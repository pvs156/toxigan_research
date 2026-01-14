#!/usr/bin/env python3
"""
Show 3D Molecular Shapes from Stage 2
"""

import torch
import numpy as np
from pathlib import Path

def main():
    # Load one of the 3D molecular graphs
    graph_file = Path('outputs/ligand_step/cache/lig/013ec2a02ba679aa293665c2b8acda7c1320891e.pt')
    print('=== 3D MOLECULAR SHAPE EXAMPLE ===')
    print(f'File: {graph_file.name}')
    print()

    # Load the graph data
    graph_data = torch.load(graph_file, weights_only=False)
    mol_graph = graph_data['data']

    print('MOLECULAR GRAPH STRUCTURE:')
    print(f'  Type: {type(mol_graph)}')
    print(f'  Available attributes: {list(mol_graph.keys())}')
    print()

    print('3D SHAPE DATA:')
    print(f'  Number of atoms: {mol_graph.z.shape[0]}')
    print(f'  Number of bonds: {mol_graph.edge_index.shape[1]}')
    print(f'  3D coordinates shape: {mol_graph.pos.shape}')
    print()

    print('ATOMIC COMPOSITION:')
    atomic_numbers = mol_graph.z.numpy()
    unique_atoms, counts = np.unique(atomic_numbers, return_counts=True)
    atom_symbols = {1: 'H', 6: 'C', 7: 'N', 8: 'O', 9: 'F', 15: 'P', 16: 'S', 17: 'Cl', 35: 'Br', 53: 'I'}
    for atom_num, count in zip(unique_atoms, counts):
        symbol = atom_symbols.get(atom_num, f'Element_{atom_num}')
        print(f'  {symbol} ({atom_num}): {count} atoms')
    print()

    print('3D COORDINATES (first 5 atoms):')
    coords = mol_graph.pos.numpy()
    for i in range(min(5, len(coords))):
        x, y, z = coords[i]
        atom_symbol = atom_symbols.get(atomic_numbers[i], f'Element_{atomic_numbers[i]}')
        print(f'  Atom {i+1} ({atom_symbol}): x={x:.3f}, y={y:.3f}, z={z:.3f} Angstroms')
    print()

    print('BOND INFORMATION (first 5 bonds):')
    edges = mol_graph.edge_index.numpy().T
    edge_attrs = mol_graph.edge_attr.numpy()
    for i in range(min(5, len(edges))):
        atom1, atom2 = edges[i]
        bond_type, is_aromatic = edge_attrs[i]
        bond_name = {1.0: 'Single', 1.5: 'Aromatic', 2.0: 'Double', 3.0: 'Triple'}.get(bond_type, f'Type_{bond_type}')
        aromatic_str = ' (Aromatic)' if is_aromatic else ''
        print(f'  Bond {i+1}: Atom {atom1+1} - Atom {atom2+1}, {bond_name}{aromatic_str}')
    print()

    print('MOLECULAR DIMENSIONS:')
    min_coords = coords.min(axis=0)
    max_coords = coords.max(axis=0)
    dimensions = max_coords - min_coords
    print(f'  X range: {min_coords[0]:.3f} to {max_coords[0]:.3f} (width: {dimensions[0]:.3f} Å)')
    print(f'  Y range: {min_coords[1]:.3f} to {max_coords[1]:.3f} (height: {dimensions[1]:.3f} Å)')
    print(f'  Z range: {min_coords[2]:.3f} to {max_coords[2]:.3f} (depth: {dimensions[2]:.3f} Å)')
    print(f'  Total volume: ~{dimensions[0] * dimensions[1] * dimensions[2]:.1f} Å³')
    print()

    # Show metadata
    if 'metadata' in graph_data:
        metadata = graph_data['metadata']
        print('MOLECULE METADATA:')
        print(f'  Original SMILES: {metadata.get("original_smiles", "N/A")}')
        print(f'  Canonical SMILES: {metadata.get("canonical_smiles", "N/A")}')
        print(f'  Molecular Weight: {metadata.get("molecular_weight", "N/A"):.2f} Da')
        print(f'  Representation Type: {metadata.get("representation_type", "N/A")}')

if __name__ == '__main__':
    main()



