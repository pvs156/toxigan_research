"""
Merge drug embeddings with pairwise protein features for multi-view learning.
"""
from __future__ import annotations
import pandas as pd
from pathlib import Path

from ..io.file_paths import PAIR_FEATS, INTERIM, MODELS, ensure_dirs

DRUG_EMBEDDINGS = MODELS / "drug_embeddings.parquet"
PAIR_FEATS_WITH_DRUGS = INTERIM / "pair_features_with_drugs.parquet"
MERGE_SUMMARY = INTERIM / "merge_summary.md"

def merge_drug_features():
    """
    Merge drug embeddings with pairwise protein features.
    
    Creates a combined dataset with:
    - Receptor features (51 dims)
    - Target features (51 dims)
    - Drug embeddings (128 dims)
    Total: ~230 dimensions
    
    Returns:
        DataFrame with merged features
    """
    ensure_dirs()
    
    print("Loading data...")
    
    # Load pairwise protein features
    pairs = pd.read_parquet(PAIR_FEATS)
    print(f"Loaded pair features: {pairs.shape}")
    print(f"  Columns: {list(pairs.columns[:10])}...")
    
    # Load drug embeddings
    drug_embeds = pd.read_parquet(DRUG_EMBEDDINGS)
    print(f"\nLoaded drug embeddings: {drug_embeds.shape}")
    print(f"  Drugs: {list(drug_embeds['drug'])}")
    
    # Rename embedding columns to have 'drug_' prefix
    embed_cols = [c for c in drug_embeds.columns if c.startswith('embed_')]
    rename_dict = {c: f"drug_{c}" for c in embed_cols}
    drug_embeds = drug_embeds.rename(columns=rename_dict)
    
    print(f"\nRenamed {len(embed_cols)} embedding columns with 'drug_' prefix")
    
    # Merge on Drug column
    print("\nMerging datasets...")
    df = pairs.merge(drug_embeds, left_on='Drug', right_on='drug', how='left', validate='m:1')
    
    # Drop redundant 'drug' column from embeddings
    if 'drug' in df.columns and 'Drug' in df.columns:
        df = df.drop(columns=['drug'])
    
    print(f"Merged dataset shape: {df.shape}")
    
    # Check for missing values
    missing = df.isnull().sum().sum()
    print(f"Missing values: {missing}")
    
    if missing > 0:
        print("\nMissing value breakdown:")
        missing_cols = df.isnull().sum()
        missing_cols = missing_cols[missing_cols > 0]
        for col, count in missing_cols.items():
            print(f"  {col}: {count}")
    
    # Identify feature groups
    metadata_cols = ['Receptor_Gene', 'Receptor_UniProt', 'Drug', 'Target_Gene', 'Target_UniProt']
    rec_cols = [c for c in df.columns if c.startswith('rec_')]
    tar_cols = [c for c in df.columns if c.startswith('tar_')]
    drug_cols = [c for c in df.columns if c.startswith('drug_')]
    
    print(f"\nFeature breakdown:")
    print(f"  Metadata: {len(metadata_cols)} columns")
    print(f"  Receptor features: {len(rec_cols)} columns")
    print(f"  Target features: {len(tar_cols)} columns")
    print(f"  Drug features: {len(drug_cols)} columns")
    print(f"  Total feature dims: {len(rec_cols) + len(tar_cols) + len(drug_cols)}")
    
    # Save merged dataset
    df.to_parquet(PAIR_FEATS_WITH_DRUGS, index=False)
    print(f"\nSaved merged dataset -> {PAIR_FEATS_WITH_DRUGS}")
    
    # Generate summary report
    generate_merge_summary(df, pairs, drug_embeds, 
                          metadata_cols, rec_cols, tar_cols, drug_cols)
    
    return df

def generate_merge_summary(df, pairs, drug_embeds, metadata_cols, rec_cols, tar_cols, drug_cols):
    """Generate markdown summary of the merge."""
    with open(MERGE_SUMMARY, 'w') as f:
        f.write("# Drug-Protein Feature Merge Summary\n\n")
        
        f.write("## Input Data\n\n")
        f.write(f"- Pairwise protein features: {pairs.shape}\n")
        f.write(f"- Drug embeddings: {drug_embeds.shape}\n\n")
        
        f.write("## Merged Dataset\n\n")
        f.write(f"- Total rows: {len(df)}\n")
        f.write(f"- Total columns: {len(df.columns)}\n")
        f.write(f"- Missing values: {df.isnull().sum().sum()}\n\n")
        
        f.write("## Feature Composition\n\n")
        f.write(f"- Metadata: {len(metadata_cols)} columns\n")
        f.write(f"  - {', '.join(metadata_cols)}\n\n")
        f.write(f"- Receptor features: {len(rec_cols)} columns\n")
        f.write(f"  - AAC: {len([c for c in rec_cols if 'aac' in c])}\n")
        f.write(f"  - PseAAC: {len([c for c in rec_cols if 'pseaac' in c])}\n")
        f.write(f"  - Length: {len([c for c in rec_cols if 'length' in c])}\n\n")
        
        f.write(f"- Target features: {len(tar_cols)} columns\n")
        f.write(f"  - AAC: {len([c for c in tar_cols if 'aac' in c])}\n")
        f.write(f"  - PseAAC: {len([c for c in tar_cols if 'pseaac' in c])}\n")
        f.write(f"  - Length: {len([c for c in tar_cols if 'length' in c])}\n\n")
        
        f.write(f"- Drug features: {len(drug_cols)} columns\n")
        f.write(f"  - GNN embeddings from molecular graphs\n\n")
        
        f.write(f"## Total Feature Dimensions\n\n")
        total_feats = len(rec_cols) + len(tar_cols) + len(drug_cols)
        f.write(f"**{total_feats} dimensions** ({len(rec_cols)} receptor + {len(tar_cols)} target + {len(drug_cols)} drug)\n\n")
        
        f.write("## Sample Statistics\n\n")
        f.write(f"- Unique receptors: {df['Receptor_Gene'].nunique()}\n")
        f.write(f"- Unique targets: {df['Target_UniProt'].nunique()}\n")
        f.write(f"- Unique drugs: {df['Drug'].nunique()}\n\n")
        
        f.write("## Pairs by Drug\n\n")
        for drug in sorted(df['Drug'].unique()):
            count = len(df[df['Drug'] == drug])
            f.write(f"- {drug}: {count} pairs\n")
        
        f.write("\n## Next Steps\n\n")
        f.write("1. Prepare training data with drug features\n")
        f.write("2. Train multi-view HormoNet model (230-dim input)\n")
        f.write("3. Evaluate improvement over protein-only model\n")
        f.write("4. Analyze drug-specific interaction patterns\n")
    
    print(f"Saved merge summary -> {MERGE_SUMMARY}")

if __name__ == "__main__":
    df = merge_drug_features()
    
    print("\n" + "="*60)
    print("Merge Complete!")
    print("="*60)
    
    print(f"\nDataset ready for multi-view training:")
    print(f"  File: {PAIR_FEATS_WITH_DRUGS}")
    print(f"  Shape: {df.shape}")
    print(f"  Features: {len([c for c in df.columns if c.startswith(('rec_', 'tar_', 'drug_'))])}")




















