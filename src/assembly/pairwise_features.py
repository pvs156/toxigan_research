from __future__ import annotations
import pandas as pd
import numpy as np
from tqdm import tqdm

from ..io.file_paths import ESR_PAIRS, PROT_FEATS, PAIR_FEATS, PAIR_SUMMARY, ensure_dirs

def run():
    ensure_dirs()
    
    print("Loading data...")
    pairs = pd.read_csv(ESR_PAIRS)
    feats = pd.read_parquet(PROT_FEATS)
    
    print(f"Pairs loaded: {len(pairs)} rows")
    print(f"Protein features loaded: {len(feats)} proteins")
    
    # Identify feature columns
    aac_cols = [c for c in feats.columns if c.startswith("aac_")]
    pseaac_cols = [c for c in feats.columns if c.startswith("pseaac_")]
    feat_cols = aac_cols + pseaac_cols
    meta_cols = ['uniprot_id', 'gene', 'drug', 'length']
    
    # Create receptor and target feature dataframes with renamed columns
    rec_feat_cols = {col: f"rec_{col}" for col in feat_cols}
    tar_feat_cols = {col: f"tar_{col}" for col in feat_cols}
    
    rec = feats[meta_cols + feat_cols].rename(columns=rec_feat_cols)
    rec = rec.rename(columns={'length': 'rec_length'})
    
    tar = feats[meta_cols + feat_cols].rename(columns=tar_feat_cols)
    tar = tar.rename(columns={'length': 'tar_length'})
    
    print("\nMerging receptor features...")
    # Merge receptor features
    df = pairs.merge(
        rec,
        left_on="Receptor_UniProt",
        right_on="uniprot_id",
        how="left"
    )
    
    # Rename receptor metadata columns
    df = df.rename(columns={
        'gene': 'rec_gene',
        'drug': 'rec_drug',
        'uniprot_id': 'rec_uniprot_id'
    })
    
    print("Merging target features...")
    # Merge target features
    df = df.merge(
        tar,
        left_on="Target_UniProt",
        right_on="uniprot_id",
        how="left"
    )
    
    # Rename target metadata columns
    df = df.rename(columns={
        'gene': 'tar_gene',
        'drug': 'tar_drug',
        'uniprot_id': 'tar_uniprot_id'
    })
    
    # Drop redundant columns (keep original Receptor_*/Target_* columns)
    cols_to_drop = ['rec_uniprot_id', 'tar_uniprot_id', 'rec_gene', 'tar_gene', 'rec_drug', 'tar_drug']
    df = df.drop(columns=[c for c in cols_to_drop if c in df.columns])
    
    # Check for missing values in feature columns
    feature_cols = [c for c in df.columns if c.startswith('rec_') or c.startswith('tar_')]
    missing_count = df[feature_cols].isna().sum().sum()
    
    print(f"\nFinal dataframe shape: {df.shape}")
    print(f"Missing values in features: {missing_count}")
    
    # Save
    df.to_parquet(PAIR_FEATS, index=False)
    print(f"\nSaved pairwise features -> {PAIR_FEATS}")
    
    # Generate summary
    with open(PAIR_SUMMARY, "w", encoding="utf-8") as f:
        f.write("# Pairwise Feature Summary\n\n")
        f.write(f"- Total pairs: {len(df)}\n")
        f.write(f"- Unique drugs: {df['Drug'].nunique()}\n")
        f.write(f"- Unique receptors: {df['Receptor_Gene'].nunique()}\n")
        f.write(f"- Unique targets: {df['Target_UniProt'].nunique()}\n")
        f.write(f"- Receptors: {sorted(df['Receptor_Gene'].unique())}\n")
        f.write(f"- Drugs: {sorted(df['Drug'].unique())}\n\n")
        
        f.write("## Feature Dimensions\n\n")
        rec_feat_count = len([c for c in df.columns if c.startswith('rec_aac') or c.startswith('rec_pseaac')])
        tar_feat_count = len([c for c in df.columns if c.startswith('tar_aac') or c.startswith('tar_pseaac')])
        f.write(f"- Receptor feature columns: {rec_feat_count}\n")
        f.write(f"  - Receptor AAC: {len([c for c in df.columns if c.startswith('rec_aac')])}\n")
        f.write(f"  - Receptor PseAAC: {len([c for c in df.columns if c.startswith('rec_pseaac')])}\n")
        f.write(f"- Target feature columns: {tar_feat_count}\n")
        f.write(f"  - Target AAC: {len([c for c in df.columns if c.startswith('tar_aac')])}\n")
        f.write(f"  - Target PseAAC: {len([c for c in df.columns if c.startswith('tar_pseaac')])}\n")
        f.write(f"- Total feature columns: {rec_feat_count + tar_feat_count}\n\n")
        
        f.write("## Data Quality\n\n")
        f.write(f"- Missing feature values: {missing_count}\n")
        f.write(f"- Complete rows: {len(df) - df[feature_cols].isna().any(axis=1).sum()}\n\n")
        
        f.write("## Pair Distribution by Drug\n\n")
        for drug in sorted(df['Drug'].unique()):
            count = len(df[df['Drug'] == drug])
            f.write(f"- {drug}: {count} pairs\n")
        
        f.write("\n## Pair Distribution by Receptor\n\n")
        for receptor in sorted(df['Receptor_Gene'].unique()):
            count = len(df[df['Receptor_Gene'] == receptor])
            f.write(f"- {receptor}: {count} pairs\n")
    
    print(f"Summary -> {PAIR_SUMMARY}")
    print("\n[OK] Pairwise feature assembly complete!")

if __name__ == "__main__":
    run()




















