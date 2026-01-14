#!/usr/bin/env python3
"""
Visualize 3D Molecular Shapes from Stage 2
"""

import torch
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from pathlib import Path

def visualize_molecule_3d(graph_file, save_plot=True):
    """Visualize a 3D molecular structure."""
    
    # Load the graph data
    print(f"Loading molecule from: {graph_file.name}")
    graph_data = torch.load(graph_file, weights_only=False)
    mol_graph = graph_data['data']
    metadata = graph_data.get('metadata', {})
    
    # Extract data
    coords = mol_graph.pos.numpy()
    atomic_numbers = mol_graph.z.numpy()
    bonds = mol_graph.edge_index.numpy().T
    
    # Atom colors and sizes
    atom_colors = {
        1: 'white',    # Hydrogen
        6: 'black',    # Carbon
        7: 'blue',     # Nitrogen
        8: 'red',      # Oxygen
        9: 'lightgreen', # Fluorine
        15: 'orange',  # Phosphorus
        16: 'yellow',  # Sulfur
        17: 'green',   # Chlorine
        35: 'brown',   # Bromine
    }
    
    atom_sizes = {
        1: 20,   # Hydrogen (small)
        6: 40,   # Carbon
        7: 40,   # Nitrogen
        8: 40,   # Oxygen
        9: 30,   # Fluorine
        15: 50,  # Phosphorus
        16: 50,  # Sulfur
        17: 45,  # Chlorine
        35: 55,  # Bromine
    }
    
    # Create 3D plot
    fig = plt.figure(figsize=(12, 8))
    ax = fig.add_subplot(111, projection='3d')
    
    # Plot bonds first (so they appear behind atoms)
    for bond in bonds:
        atom1, atom2 = bond
        x_coords = [coords[atom1][0], coords[atom2][0]]
        y_coords = [coords[atom1][1], coords[atom2][1]]
        z_coords = [coords[atom1][2], coords[atom2][2]]
        ax.plot(x_coords, y_coords, z_coords, 'k-', alpha=0.6, linewidth=1)
    
    # Plot atoms
    for i, (coord, atom_num) in enumerate(zip(coords, atomic_numbers)):
        color = atom_colors.get(atom_num, 'gray')
        size = atom_sizes.get(atom_num, 40)
        ax.scatter(coord[0], coord[1], coord[2], 
                  c=color, s=size, alpha=0.8, edgecolors='black', linewidth=0.5)
    
    # Customize plot
    ax.set_xlabel('X (Angstroms)')
    ax.set_ylabel('Y (Angstroms)')
    ax.set_zlabel('Z (Angstroms)')
    
    # Title with molecule info
    smiles = metadata.get('canonical_smiles', 'Unknown')
    mw = metadata.get('molecular_weight', 0)
    title = f'3D Molecular Structure\n'
    title += f'SMILES: {smiles[:50]}{"..." if len(smiles) > 50 else ""}\n'
    title += f'MW: {mw:.1f} Da, Atoms: {len(coords)}'
    ax.set_title(title, fontsize=10)
    
    # Make axes equal
    max_range = np.array([coords[:,0].max()-coords[:,0].min(),
                         coords[:,1].max()-coords[:,1].min(),
                         coords[:,2].max()-coords[:,2].min()]).max() / 2.0
    mid_x = (coords[:,0].max()+coords[:,0].min()) * 0.5
    mid_y = (coords[:,1].max()+coords[:,1].min()) * 0.5
    mid_z = (coords[:,2].max()+coords[:,2].min()) * 0.5
    ax.set_xlim(mid_x - max_range, mid_x + max_range)
    ax.set_ylim(mid_y - max_range, mid_y + max_range)
    ax.set_zlim(mid_z - max_range, mid_z + max_range)
    
    # Add legend
    legend_elements = []
    unique_atoms = np.unique(atomic_numbers)
    atom_symbols = {1: 'H', 6: 'C', 7: 'N', 8: 'O', 9: 'F', 15: 'P', 16: 'S', 17: 'Cl', 35: 'Br'}
    for atom_num in unique_atoms:
        symbol = atom_symbols.get(atom_num, f'Element_{atom_num}')
        color = atom_colors.get(atom_num, 'gray')
        legend_elements.append(plt.Line2D([0], [0], marker='o', color='w', 
                                        markerfacecolor=color, markersize=8, label=symbol))
    ax.legend(handles=legend_elements, loc='upper right')
    
    plt.tight_layout()
    
    if save_plot:
        plot_file = f'molecule_3d_{graph_file.stem}.png'
        plt.savefig(plot_file, dpi=300, bbox_inches='tight')
        print(f"3D visualization saved as: {plot_file}")
    
    plt.show()
    return fig

def create_2d_projection(graph_file, save_plot=True):
    """Create 2D projections of the 3D molecule."""
    
    # Load the graph data
    graph_data = torch.load(graph_file, weights_only=False)
    mol_graph = graph_data['data']
    metadata = graph_data.get('metadata', {})
    
    coords = mol_graph.pos.numpy()
    atomic_numbers = mol_graph.z.numpy()
    bonds = mol_graph.edge_index.numpy().T
    
    # Atom colors
    atom_colors = {1: 'white', 6: 'black', 7: 'blue', 8: 'red', 9: 'lightgreen', 
                   15: 'orange', 16: 'yellow', 17: 'green', 35: 'brown'}
    
    # Create 2D projections
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    projections = [
        ('XY Plane', coords[:, 0], coords[:, 1]),
        ('XZ Plane', coords[:, 0], coords[:, 2]),
        ('YZ Plane', coords[:, 1], coords[:, 2])
    ]
    
    for ax, (title, x_coords, y_coords) in zip(axes, projections):
        # Plot bonds
        for bond in bonds:
            atom1, atom2 = bond
            ax.plot([x_coords[atom1], x_coords[atom2]], 
                   [y_coords[atom1], y_coords[atom2]], 'k-', alpha=0.6, linewidth=1)
        
        # Plot atoms
        for i, atom_num in enumerate(atomic_numbers):
            color = atom_colors.get(atom_num, 'gray')
            ax.scatter(x_coords[i], y_coords[i], c=color, s=40, 
                      alpha=0.8, edgecolors='black', linewidth=0.5)
        
        ax.set_title(title)
        ax.set_xlabel('Angstroms')
        ax.set_ylabel('Angstroms')
        ax.grid(True, alpha=0.3)
        ax.set_aspect('equal')
    
    smiles = metadata.get('canonical_smiles', 'Unknown')
    fig.suptitle(f'2D Projections - {smiles[:60]}{"..." if len(smiles) > 60 else ""}', fontsize=10)
    plt.tight_layout()
    
    if save_plot:
        plot_file = f'molecule_2d_{graph_file.stem}.png'
        plt.savefig(plot_file, dpi=300, bbox_inches='tight')
        print(f"2D projections saved as: {plot_file}")
    
    plt.show()
    return fig

def main():
    # Get some example molecules
    cache_dir = Path('outputs/ligand_step/cache/lig')
    graph_files = list(cache_dir.glob('*.pt'))
    
    if not graph_files:
        print("No molecular graph files found!")
        return
    
    print(f"Found {len(graph_files)} molecular structures")
    print("Visualizing first 3 molecules...")
    
    # Visualize first few molecules
    for i, graph_file in enumerate(graph_files[:3]):
        print(f"\n=== Molecule {i+1} ===")
        
        # Show 3D structure
        try:
            visualize_molecule_3d(graph_file, save_plot=True)
        except Exception as e:
            print(f"Error creating 3D plot: {e}")
        
        # Show 2D projections
        try:
            create_2d_projection(graph_file, save_plot=True)
        except Exception as e:
            print(f"Error creating 2D projections: {e}")
    
    print("\nVisualization complete! Check the generated PNG files.")

if __name__ == '__main__':
    main()



