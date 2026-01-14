#!/usr/bin/env python3
"""
Fix drug features and labels in the augmented dataset.

This script:
1. Restores drug features by merging drug embeddings
2. Improves labels by using real BioGRID/DrugBank interactions
"""

import sys
from pathlib import Path
import argparse

import pandas as pd
import numpy as np
from tqdm import tqdm

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Paths
DRUG_EMBEDDINGS = Path("models/drug_embeddings.parquet")
AUGMENTED_DATA = Path("data/interim/pair_features_all_sources.parquet")
BIOGRID_DATA = Path("data/external/biogrid_interactions.csv")
DRUGBANK_DATA = Path("data/external/drugbank_interactions.csv")
OUTPUT_FILE = Path("data/interim/pair_features_fixed.parquet")

# Drug name mapping (from long aliases to simple names)
DRUG_NAME_MAPPING = {
    'ASPIRIN': ['ASPIRIN', 'acetylsalicylic acid'],
    'CELECOXIB': ['CELECOXIB', 'Celebrex', 'CLX', 'Celecoxib'],
    'DICLOFENAC': ['DICLOFENAC', 'Diclofenac'],
    'IBUPROFEN': ['IBUPROFEN', 'Ibuprofen', 'ibuprofen'],
    'NAPROXEN': ['NAPROXEN', 'Naproxen', 'naproxen']
}

def normalize_drug_name(drug_string: str) -> str:
    """
    Extract simple drug name from long alias string.
    
    Example: "IBUPROFEN::Ibuprofen::Motrin" -> "IBUPROFEN"
    """
    if pd.isna(drug_string) or drug_string == '':
        return None
    
    drug_string = str(drug_string).upper()
    
    # Check each known drug
    for simple_name, aliases in DRUG_NAME_MAPPING.items():
        for alias in aliases:
            if alias.upper() in drug_string:
                return simple_name
    
    return None

def restore_drug_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Restore drug features by merging drug embeddings.
    
    Args:
        df: Dataset without drug features
        
    Returns:
        Dataset with drug features merged
    """
    print("\n" + "=" * 80)
    print("FIX 1: RESTORING DRUG FEATURES")
    print("=" * 80)
    
    # Load drug embeddings
    print(f"\nLoading drug embeddings from {DRUG_EMBEDDINGS}...")
    if not DRUG_EMBEDDINGS.exists():
        raise FileNotFoundError(f"Drug embeddings not found: {DRUG_EMBEDDINGS}")
    
    drug_embeds = pd.read_parquet(DRUG_EMBEDDINGS)
    print(f"Loaded {len(drug_embeds)} drug embeddings")
    print(f"Drugs: {list(drug_embeds['drug'].unique())}")
    
    # Rename embedding columns to have 'drug_' prefix
    embed_cols = [c for c in drug_embeds.columns if c.startswith('embed_')]
    rename_dict = {c: f"drug_{c.replace('embed_', 'embed_')}" for c in embed_cols}
    drug_embeds = drug_embeds.rename(columns=rename_dict)
    print(f"Renamed {len(embed_cols)} embedding columns with 'drug_' prefix")
    
    # Normalize drug names in main dataset
    print("\nNormalizing drug names in dataset...")
    df = df.copy()
    df['Drug_Normalized'] = df['Drug'].apply(normalize_drug_name)
    
    # Count matches
    matched = df['Drug_Normalized'].notna().sum()
    unmatched = df['Drug_Normalized'].isna().sum()
    print(f"Matched drugs: {matched} samples")
    print(f"Unmatched drugs: {unmatched} samples")
    
    # Merge drug embeddings
    print("\nMerging drug embeddings...")
    df = df.merge(
        drug_embeds,
        left_on='Drug_Normalized',
        right_on='drug',
        how='left',
        validate='m:1'
    )
    
    # Drop redundant columns
    if 'drug' in df.columns:
        df = df.drop(columns=['drug'])
    if 'Drug_Normalized' in df.columns:
        df = df.drop(columns=['Drug_Normalized'])
    
    # Fill missing drug features with zeros
    drug_feature_cols = [c for c in df.columns if c.startswith('drug_')]
    print(f"\nFilling missing drug features with zeros...")
    df[drug_feature_cols] = df[drug_feature_cols].fillna(0.0)
    
    # Count drug features
    drug_feature_count = len(drug_feature_cols)
    print(f"Drug features added: {drug_feature_count}")
    
    # Verify
    rec_cols = [c for c in df.columns if c.startswith('rec_')]
    tar_cols = [c for c in df.columns if c.startswith('tar_')]
    total_features = len(rec_cols) + len(tar_cols) + len(drug_feature_cols)
    print(f"\nTotal features: {total_features} ({len(rec_cols)} receptor + {len(tar_cols)} target + {drug_feature_count} drug)")
    
    return df

def improve_labels_with_real_interactions(df: pd.DataFrame) -> pd.DataFrame:
    """
    Improve labels by using real BioGRID/DrugBank interactions.
    
    Args:
        df: Dataset with current labels
        
    Returns:
        Dataset with improved labels
    """
    print("\n" + "=" * 80)
    print("FIX 2: IMPROVING LABELS WITH REAL INTERACTIONS")
    print("=" * 80)
    
    # Load interaction data
    print(f"\nLoading BioGRID interactions from {BIOGRID_DATA}...")
    if BIOGRID_DATA.exists():
        biogrid = pd.read_csv(BIOGRID_DATA)
        print(f"Loaded {len(biogrid)} BioGRID interactions")
    else:
        print("BioGRID data not found, skipping...")
        biogrid = pd.DataFrame()
    
    print(f"\nLoading DrugBank interactions from {DRUGBANK_DATA}...")
    if DRUGBANK_DATA.exists():
        drugbank = pd.read_csv(DRUGBANK_DATA)
        print(f"Loaded {len(drugbank)} DrugBank interactions")
    else:
        print("DrugBank data not found, skipping...")
        drugbank = pd.DataFrame()
    
    # Create interaction lookup sets
    biogrid_pairs = set()
    if not biogrid.empty and 'GeneA' in biogrid.columns and 'GeneB' in biogrid.columns:
        for _, row in biogrid.iterrows():
            gene_a = str(row['GeneA']).strip().upper()
            gene_b = str(row['GeneB']).strip().upper()
            biogrid_pairs.add((gene_a, gene_b))
            biogrid_pairs.add((gene_b, gene_a))  # Add reverse pair
    
    drugbank_pairs = set()
    if not drugbank.empty and 'Drug' in drugbank.columns and 'Target_Gene' in drugbank.columns:
        for _, row in drugbank.iterrows():
            drug = str(row['Drug']).strip().upper()
            target = str(row['Target_Gene']).strip().upper()
            drugbank_pairs.add((drug, target))
    
    print(f"\nBioGRID pairs: {len(biogrid_pairs)}")
    print(f"DrugBank pairs: {len(drugbank_pairs)}")
    
    # Create new labels based on real interactions
    print("\nCreating labels from real interactions...")
    new_labels = []
    label_sources = []
    
    for idx, row in tqdm(df.iterrows(), total=len(df), desc="Processing samples"):
        receptor = str(row.get('Receptor_Gene', '')).strip().upper()
        target = str(row.get('Target_Gene', '')).strip().upper()
        drug = normalize_drug_name(str(row.get('Drug', '')))
        if drug:
            drug = drug.upper()
        
        # Check BioGRID (receptor-target interaction)
        has_biogrid = False
        if receptor and target:
            has_biogrid = (receptor, target) in biogrid_pairs
        
        # Check DrugBank (drug-target interaction)
        has_drugbank = False
        if drug and target:
            has_drugbank = (drug, target) in drugbank_pairs
        
        # Determine label and source
        if has_biogrid and has_drugbank:
            new_labels.append(1)
            label_sources.append('both')
        elif has_biogrid:
            new_labels.append(1)
            label_sources.append('biogrid')
        elif has_drugbank:
            new_labels.append(1)
            label_sources.append('drugbank')
        else:
            # Fallback to pAff threshold
            paff = row.get('pAff', np.nan)
            if pd.notna(paff) and paff > 5.0:
                new_labels.append(1)
                label_sources.append('paff_fallback')
            else:
                new_labels.append(0)
                label_sources.append('none')
    
    # Update labels
    df = df.copy()
    df['label'] = new_labels
    df['label_source'] = label_sources
    
    # Print statistics
    print("\nLabel statistics:")
    label_counts = pd.Series(new_labels).value_counts()
    print(f"  Positive (1): {label_counts.get(1, 0)}")
    print(f"  Negative (0): {label_counts.get(0, 0)}")
    
    print("\nLabel source statistics:")
    source_counts = pd.Series(label_sources).value_counts()
    for source, count in source_counts.items():
        print(f"  {source}: {count}")
    
    return df

def main():
    """Main function to fix drug features and labels."""
    parser = argparse.ArgumentParser(description="Fix drug features and labels")
    parser.add_argument("--input", type=Path, default=AUGMENTED_DATA,
                       help="Input dataset path")
    parser.add_argument("--output", type=Path, default=OUTPUT_FILE,
                       help="Output dataset path")
    parser.add_argument("--skip-drugs", action="store_true",
                       help="Skip drug feature restoration")
    parser.add_argument("--skip-labels", action="store_true",
                       help="Skip label improvement")
    
    args = parser.parse_args()
    
    print("=" * 80)
    print("FIXING DRUG FEATURES AND LABELS")
    print("=" * 80)
    
    # Load dataset
    print(f"\nLoading dataset from {args.input}...")
    if not args.input.exists():
        raise FileNotFoundError(f"Input dataset not found: {args.input}")
    
    df = pd.read_parquet(args.input)
    print(f"Loaded {len(df)} samples")
    print(f"Columns: {len(df.columns)}")
    
    # Fix 1: Restore drug features
    if not args.skip_drugs:
        df = restore_drug_features(df)
    else:
        print("\nSkipping drug feature restoration")
    
    # Fix 2: Improve labels
    if not args.skip_labels:
        df = improve_labels_with_real_interactions(df)
    else:
        print("\nSkipping label improvement")
    
    # Save fixed dataset
    print("\n" + "=" * 80)
    print("SAVING FIXED DATASET")
    print("=" * 80)
    
    args.output.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(args.output, index=False)
    print(f"\nSaved fixed dataset to {args.output}")
    print(f"Shape: {df.shape}")
    
    # Final summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    
    rec_cols = [c for c in df.columns if c.startswith('rec_')]
    tar_cols = [c for c in df.columns if c.startswith('tar_')]
    drug_cols = [c for c in df.columns if c.startswith('drug_')]
    
    print(f"\nFeatures:")
    print(f"  Receptor: {len(rec_cols)}")
    print(f"  Target: {len(tar_cols)}")
    print(f"  Drug: {len(drug_cols)}")
    print(f"  Total: {len(rec_cols) + len(tar_cols) + len(drug_cols)}")
    
    if 'label' in df.columns:
        label_counts = df['label'].value_counts()
        print(f"\nLabels:")
        print(f"  Positive: {label_counts.get(1, 0)}")
        print(f"  Negative: {label_counts.get(0, 0)}")
    
    if 'label_source' in df.columns:
        source_counts = df['label_source'].value_counts()
        print(f"\nLabel sources:")
        for source, count in source_counts.items():
            print(f"  {source}: {count}")
    
    print("\n" + "=" * 80)
    print("FIXES COMPLETE!")
    print("=" * 80)

if __name__ == "__main__":
    main()


