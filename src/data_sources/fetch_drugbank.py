"""
DrugBank database connector.

To use with real data:
1. Register at https://go.drugbank.com/
2. Download DrugBank database (XML or CSV)
3. Place in data/external/drugbank/
4. Parse using this module
"""
import pandas as pd
from pathlib import Path
import xml.etree.ElementTree as ET

def fetch_drugbank_targets(drugbank_xml_path=None, use_simulation=False):
    """
    Extract drug-target interactions from DrugBank.
    
    Args:
        drugbank_xml_path: Path to DrugBank XML file
        use_simulation: If True, generate simulated data
    
    Returns:
        DataFrame with drug-target interactions
    """
    output_path = Path("data/external/drugbank_interactions.csv")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    if use_simulation or drugbank_xml_path is None:
        print("SIMULATION MODE: Generating realistic drug-target data")
        print("(Provide drugbank_xml_path for real data)")
        
        interactions = simulate_drugbank_interactions()
        interactions.to_csv(output_path, index=False)
        print(f"Simulated {len(interactions)} drug-target interactions -> {output_path}")
        return str(output_path)
    
    print(f"Parsing DrugBank XML: {drugbank_xml_path}")
    
    try:
        tree = ET.parse(drugbank_xml_path)
        root = tree.getroot()
        
        ns = {'db': 'http://www.drugbank.ca'}
        
        records = []
        for drug in root.findall('db:drug', ns):
            drug_name = drug.find('db:name', ns).text
            
            # Extract targets
            targets = drug.find('db:targets', ns)
            if targets is not None:
                for target in targets.findall('db:target', ns):
                    target_name = target.find('db:name', ns)
                    gene_name = target.find('.//db:gene-name', ns)
                    uniprot = target.find('.//db:id[@database="UniProtKB"]', ns)
                    
                    if gene_name is not None:
                        records.append({
                            'Drug': drug_name.upper(),
                            'Target_Gene': gene_name.text,
                            'Target_UniProt': uniprot.text if uniprot is not None else '',
                            'Interaction_Type': 'target'
                        })
        
        df = pd.DataFrame(records)
        df.to_csv(output_path, index=False)
        
        print(f"Extracted {len(df)} drug-target interactions -> {output_path}")
        return str(output_path)
        
    except Exception as e:
        print(f"Error parsing DrugBank: {e}")
        print("Falling back to simulation mode...")
        return fetch_drugbank_targets(use_simulation=True)

def simulate_drugbank_interactions():
    """
    Generate realistic drug-target interaction data for NSAIDs.
    
    Based on known pharmacology:
    - NSAIDs primarily target COX enzymes (PTGS1, PTGS2)
    - Some have off-target effects
    - Celecoxib is COX-2 selective
    """
    # Known NSAID targets from pharmacology
    interactions = [
        # Aspirin - non-selective COX inhibitor
        ('ASPIRIN', 'PTGS1', 'P23219', 1.0),
        ('ASPIRIN', 'PTGS2', 'P35354', 0.9),
        ('ASPIRIN', 'ALB', 'P02768', 0.7),  # Plasma binding
        
        # Celecoxib - COX-2 selective
        ('CELECOXIB', 'PTGS2', 'P35354', 1.0),
        ('CELECOXIB', 'PTGS1', 'P23219', 0.2),  # Weak
        
        # Diclofenac - non-selective
        ('DICLOFENAC', 'PTGS1', 'P23219', 0.9),
        ('DICLOFENAC', 'PTGS2', 'P35354', 0.9),
        ('DICLOFENAC', 'ALB', 'P02768', 0.8),
        
        # Ibuprofen - non-selective
        ('IBUPROFEN', 'PTGS1', 'P23219', 0.95),
        ('IBUPROFEN', 'PTGS2', 'P35354', 0.85),
        ('IBUPROFEN', 'ALB', 'P02768', 0.7),
        
        # Naproxen - non-selective
        ('NAPROXEN', 'PTGS1', 'P23219', 0.95),
        ('NAPROXEN', 'PTGS2', 'P35354', 0.90),
        ('NAPROXEN', 'ALB', 'P02768', 0.75),
    ]
    
    records = []
    for drug, gene, uniprot, affinity in interactions:
        records.append({
            'Drug': drug,
            'Target_Gene': gene,
            'Target_UniProt': uniprot,
            'Interaction_Type': 'target',
            'Affinity': affinity
        })
    
    df = pd.DataFrame(records)
    print(f"Generated {len(df)} drug-target interactions")
    
    for drug in df['Drug'].unique():
        count = len(df[df['Drug'] == drug])
        print(f"  {drug}: {count} targets")
    
    return df

if __name__ == "__main__":
    # Example usage
    output = fetch_drugbank_targets(use_simulation=True)
    
    # Load and display
    df = pd.read_csv(output)
    print(f"\nLoaded {len(df)} drug-target interactions")
    print("\nSample interactions:")
    print(df.head(10))




















