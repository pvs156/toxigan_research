"""
Molecular feature extraction utilities for drug graphs.
"""
import torch
from rdkit import Chem
from rdkit.Chem import Descriptors, rdMolDescriptors

# Atom feature definitions
ATOM_TYPES = ['C', 'N', 'O', 'S', 'F', 'P', 'Cl', 'Br', 'I', 'H', 'other']
HYBRIDIZATION_TYPES = [
    Chem.rdchem.HybridizationType.SP,
    Chem.rdchem.HybridizationType.SP2,
    Chem.rdchem.HybridizationType.SP3,
    Chem.rdchem.HybridizationType.SP3D,
    Chem.rdchem.HybridizationType.SP3D2,
    Chem.rdchem.HybridizationType.UNSPECIFIED
]

def one_hot_encode(value, options):
    """One-hot encode a value given a list of options."""
    encoding = [0] * len(options)
    if value in options:
        encoding[options.index(value)] = 1
    else:
        encoding[-1] = 1  # unknown category
    return encoding

def get_atom_features(atom):
    """
    Extract atom-level features for GNN input.
    
    Returns a feature vector with:
    - Atom type (one-hot encoded)
    - Degree
    - Formal charge
    - Number of hydrogens
    - Aromaticity
    - Hybridization (one-hot encoded)
    """
    features = []
    
    # Atom type (one-hot)
    atom_symbol = atom.GetSymbol()
    features.extend(one_hot_encode(atom_symbol, ATOM_TYPES))
    
    # Degree (number of bonded neighbors)
    features.append(atom.GetTotalDegree())
    
    # Formal charge
    features.append(atom.GetFormalCharge())
    
    # Number of hydrogens
    features.append(atom.GetTotalNumHs())
    
    # Aromaticity
    features.append(int(atom.GetIsAromatic()))
    
    # Hybridization (one-hot)
    features.extend(one_hot_encode(atom.GetHybridization(), HYBRIDIZATION_TYPES))
    
    return torch.tensor(features, dtype=torch.float)

def get_bond_features(bond):
    """
    Extract bond-level features.
    
    Returns a feature vector with:
    - Bond type (single, double, triple, aromatic)
    - Conjugation
    - Ring membership
    """
    features = []
    
    # Bond type (one-hot)
    bond_types = [
        Chem.rdchem.BondType.SINGLE,
        Chem.rdchem.BondType.DOUBLE,
        Chem.rdchem.BondType.TRIPLE,
        Chem.rdchem.BondType.AROMATIC
    ]
    features.extend(one_hot_encode(bond.GetBondType(), bond_types + ['other']))
    
    # Conjugation
    features.append(int(bond.GetIsConjugated()))
    
    # Ring membership
    features.append(int(bond.IsInRing()))
    
    return torch.tensor(features, dtype=torch.float)

def get_mol_properties(mol):
    """
    Calculate molecular-level properties.
    
    Returns a dictionary of scalar properties.
    """
    return {
        'molecular_weight': Descriptors.MolWt(mol),
        'logp': Descriptors.MolLogP(mol),
        'num_atoms': mol.GetNumAtoms(),
        'num_bonds': mol.GetNumBonds(),
        'num_rings': rdMolDescriptors.CalcNumRings(mol),
        'tpsa': Descriptors.TPSA(mol),  # Topological polar surface area
    }

def validate_smiles(smiles):
    """
    Validate a SMILES string and return the molecule.
    
    Args:
        smiles: SMILES string
    
    Returns:
        RDKit molecule object or None if invalid
    """
    try:
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return None
        # Add hydrogens for complete representation
        mol = Chem.AddHs(mol)
        return mol
    except Exception as e:
        print(f"Error parsing SMILES '{smiles}': {e}")
        return None

if __name__ == "__main__":
    # Test with a simple molecule
    smiles = "CC(=O)Oc1ccccc1C(=O)O"  # Aspirin
    mol = validate_smiles(smiles)
    
    if mol:
        print(f"SMILES: {smiles}")
        print(f"Molecule: {Chem.MolToSmiles(mol)}")
        
        # Test atom features
        atom = mol.GetAtomWithIdx(0)
        feat = get_atom_features(atom)
        print(f"\nAtom 0 features: {feat.shape} dimensions")
        print(f"Feature vector: {feat[:10]}...")  # first 10
        
        # Test bond features
        if mol.GetNumBonds() > 0:
            bond = mol.GetBondWithIdx(0)
            bond_feat = get_bond_features(bond)
            print(f"\nBond 0 features: {bond_feat.shape} dimensions")
            print(f"Feature vector: {bond_feat}")
        
        # Test molecular properties
        props = get_mol_properties(mol)
        print(f"\nMolecular properties:")
        for key, val in props.items():
            print(f"  {key}: {val:.2f}")
    else:
        print("Failed to parse SMILES")




















