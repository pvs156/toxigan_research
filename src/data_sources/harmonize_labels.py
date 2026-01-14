"""
Harmonize interaction labels from multiple sources and generate binary labels.
"""
import pandas as pd
import numpy as np
from pathlib import Path

from ..io.file_paths import INTERIM

PAIR_FEATS_WITH_DRUGS = INTERIM / "pair_features_with_drugs.parquet"
BIOGRID_DATA = Path("data/external/biogrid_interactions.csv")
DRUGBANK_DATA = Path("data/external/drugbank_interactions.csv")
LABELED_DATA = Path("data/processed/pair_features_with_labels.parquet")

def create_interaction_labels(pair_features_path=None, 
                              biogrid_path=None,
                              drugbank_path=None,
                              output_path=None,
                              label_strategy='combined'):
    """
    Generate binary interaction labels for receptor-target pairs.
    
    Label strategies:
    - 'biogrid': Use protein-protein interactions only
    - 'drugbank': Use drug-target interactions only
    - 'combined': Use both sources (recommended)
    
    Args:
        pair_features_path: Path to pairwise features
        biogrid_path: Path to BioGRID interactions
        drugbank_path: Path to DrugBank interactions
        output_path: Where to save labeled data
        label_strategy: How to combine evidence
    
    Returns:
        Path to saved labeled dataset
    """
    # Set default paths
    if pair_features_path is None:
        pair_features_path = PAIR_FEATS_WITH_DRUGS
    if biogrid_path is None:
        biogrid_path = BIOGRID_DATA
    if drugbank_path is None:
        drugbank_path = DRUGBANK_DATA
    if output_path is None:
        output_path = LABELED_DATA
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    print("Loading pairwise features...")
    pairs = pd.read_parquet(pair_features_path)
    print(f"Loaded {len(pairs)} receptor-target pairs")
    
    # Load interaction data
    print("\nLoading interaction databases...")
    
    biogrid_interactions = None
    if biogrid_path.exists():
        biogrid_interactions = pd.read_csv(biogrid_path)
        print(f"  BioGRID: {len(biogrid_interactions)} interactions")
    else:
        print(f"  BioGRID: File not found at {biogrid_path}")
    
    drugbank_interactions = None
    if drugbank_path.exists():
        drugbank_interactions = pd.read_csv(drugbank_path)
        print(f"  DrugBank: {len(drugbank_interactions)} interactions")
    else:
        print(f"  DrugBank: File not found at {drugbank_path}")
    
    # Generate labels
    print(f"\nGenerating labels using '{label_strategy}' strategy...")
    
    labels = []
    label_sources = []
    
    for idx, row in pairs.iterrows():
        receptor_gene = row['Receptor_Gene']
        target_gene = row['Target_Gene']
        drug = row['Drug']
        
        has_ppi = False
        has_drug_target = False
        
        # Check BioGRID for protein-protein interaction
        if biogrid_interactions is not None:
            # Check both directions
            ppi_match = (
                ((biogrid_interactions['GeneA'] == receptor_gene) & 
                 (biogrid_interactions['GeneB'] == target_gene)) |
                ((biogrid_interactions['GeneA'] == target_gene) & 
                 (biogrid_interactions['GeneB'] == receptor_gene))
            )
            has_ppi = ppi_match.any()
        
        # Check DrugBank for drug-target interaction
        if drugbank_interactions is not None:
            drug_target_match = (
                (drugbank_interactions['Drug'] == drug) &
                (drugbank_interactions['Target_Gene'] == target_gene)
            )
            has_drug_target = drug_target_match.any()
        
        # Determine label based on strategy
        if label_strategy == 'biogrid':
            label = 1 if has_ppi else 0
            source = 'PPI' if has_ppi else 'None'
        elif label_strategy == 'drugbank':
            label = 1 if has_drug_target else 0
            source = 'DrugTarget' if has_drug_target else 'None'
        else:  # combined
            label = 1 if (has_ppi or has_drug_target) else 0
            if has_ppi and has_drug_target:
                source = 'PPI+DrugTarget'
            elif has_ppi:
                source = 'PPI'
            elif has_drug_target:
                source = 'DrugTarget'
            else:
                source = 'None'
        
        labels.append(label)
        label_sources.append(source)
    
    pairs['label'] = labels
    pairs['label_source'] = label_sources
    
    # Statistics
    print(f"\nLabel Statistics:")
    print(f"  Total pairs: {len(pairs)}")
    print(f"  Positive (1): {sum(labels)} ({sum(labels)/len(labels)*100:.1f}%)")
    print(f"  Negative (0): {len(labels) - sum(labels)} ({(len(labels) - sum(labels))/len(labels)*100:.1f}%)")
    
    print(f"\nLabel Sources:")
    for source, count in pd.Series(label_sources).value_counts().items():
        print(f"  {source}: {count}")
    
    print(f"\nBy Drug:")
    for drug in pairs['Drug'].unique():
        drug_pairs = pairs[pairs['Drug'] == drug]
        pos = sum(drug_pairs['label'])
        total = len(drug_pairs)
        print(f"  {drug}: {pos}/{total} positive ({pos/total*100:.1f}%)")
    
    print(f"\nBy Receptor:")
    for receptor in pairs['Receptor_Gene'].unique():
        rec_pairs = pairs[pairs['Receptor_Gene'] == receptor]
        pos = sum(rec_pairs['label'])
        total = len(rec_pairs)
        print(f"  {receptor}: {pos}/{total} positive ({pos/total*100:.1f}%)")
    
    # Check class balance
    class_ratio = sum(labels) / len(labels)
    if class_ratio < 0.1 or class_ratio > 0.9:
        print(f"\n[WARNING] Severe class imbalance detected: {class_ratio:.2%} positive")
        print("Consider using:")
        print("  - Class weights in training")
        print("  - SMOTE or other oversampling")
        print("  - Focal loss")
    
    # Save labeled data
    pairs.to_parquet(output_path, index=False)
    print(f"\nSaved labeled dataset -> {output_path}")
    
    return str(output_path)

def generate_realistic_labels(output_path=None):
    """
    Generate realistic labels using simulated interaction data.
    
    This is useful for testing the pipeline before real data is available.
    """
    print("Generating realistic simulated labels...")
    
    # First, ensure interaction data exists
    from .fetch_biogrid import fetch_biogrid_interactions
    from .fetch_drugbank import fetch_drugbank_targets
    
    # Load pairs to get gene list
    pairs = pd.read_parquet(PAIR_FEATS_WITH_DRUGS)
    all_genes = list(set(pairs['Receptor_Gene']) | set(pairs['Target_Gene']))
    
    print(f"Found {len(all_genes)} unique genes in pairwise features")
    
    # Fetch simulated interactions
    fetch_biogrid_interactions(all_genes, use_simulation=True)
    fetch_drugbank_targets(use_simulation=True)
    
    # Generate labels
    labeled_path = create_interaction_labels(
        label_strategy='combined',
        output_path=output_path
    )
    
    return labeled_path

if __name__ == "__main__":
    # Generate realistic labels for testing
    labeled_path = generate_realistic_labels()
    
    # Load and inspect
    df = pd.read_parquet(labeled_path)
    print(f"\nLabeled dataset shape: {df.shape}")
    print(f"Columns: {list(df.columns)}")
    
    # Show sample
    print(f"\nSample labeled pairs:")
    sample_cols = ['Receptor_Gene', 'Drug', 'Target_Gene', 'label', 'label_source']
    print(df[sample_cols].head(20))




















