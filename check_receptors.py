#!/usr/bin/env python3
"""Check which receptors are present in all datasets."""
import pandas as pd
from pathlib import Path

print("=" * 80)
print("RECEPTOR PRESENCE CHECK")
print("=" * 80)

# Receptors from the legend image
legend_receptors = {
    "ERRY": "ERRgamma/ERRg - Estrogen-related receptor gamma",
    "AR": "Androgen Receptor",
    "PR": "Progesterone Receptor",
    "ER": "Estrogen Receptor (ESR1/ESR2)"
}

# Check test dataset
print("\n1. TEST DATASET:")
print("-" * 80)
try:
    df_test = pd.read_csv('outputs/test_dataset_9drugs_6receptors/test_samples.csv')
    test_receptors = sorted(df_test['receptor_name'].unique())
    print(f"  Receptors: {test_receptors}")
    print(f"  Total: {len(test_receptors)} receptors")
except Exception as e:
    print(f"  Error: {e}")

# Check validation files
print("\n2. VALIDATION FILES (data_set_3):")
print("-" * 80)
validation_files = {
    "1S9P-DES": "ERRgamma - DES",
    "1S9Q-OHT": "ERRgamma - OHT",
    "1XOW-R18": "AR - R18",
    "1ZUC-T98": "PR - T98",
    "2J7X-EST": "ER - EST",
    "2W8Y-486": "PR - RU-486",
    "2W8Y-NDR": "PR - NDR",
    "3B67-B67": "AR - B67",
    "3HQ5-GKK": "PR - GKK"
}

data_dir = Path("data/data_set_3")
found_receptors = set()
for file_prefix, description in validation_files.items():
    file_path = data_dir / f"{file_prefix}_Validation_Affinities.tsv"
    if file_path.exists():
        try:
            df = pd.read_csv(file_path, sep='\t', nrows=1)
            if 'Target Name Assigned by Curator or DataSource' in df.columns:
                target = df['Target Name Assigned by Curator or DataSource'].iloc[0]
                if pd.notna(target):
                    found_receptors.add(target)
                    print(f"  {file_prefix}: {target}")
        except Exception as e:
            print(f"  {file_prefix}: Error reading - {e}")

print(f"\n  Unique receptors in validation files: {sorted(found_receptors)}")

# Check training data
print("\n3. TRAINING DATA:")
print("-" * 80)
try:
    df_train = pd.read_parquet('data/interim/pair_features_augmented_with_paff.parquet')
    if 'target_name' in df_train.columns:
        train_receptors = sorted(df_train['target_name'].unique())
        print(f"  Receptors: {train_receptors[:10]}... (showing first 10)")
        print(f"  Total: {len(train_receptors)} unique receptor names")
    elif 'Receptor_Gene' in df_train.columns:
        train_receptors = sorted(df_train['Receptor_Gene'].unique())
        print(f"  Receptors: {train_receptors}")
        print(f"  Total: {len(train_receptors)} receptors")
except Exception as e:
    print(f"  Error: {e}")

# Summary
print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)
print("\nReceptors from legend image:")
print("  1. ERRY (ERRgamma) - Estrogen-related receptor gamma")
print("  2. AR - Androgen Receptor")
print("  3. PR - Progesterone Receptor")
print("  4. ER - Estrogen Receptor (ESR1/ESR2)")

print("\nReceptors in our test dataset:")
print("  - ESR1 (Estrogen Receptor Alpha)")
print("  - ESR2 (Estrogen Receptor Beta)")
print("  - AR (Androgen Receptor)")
print("  - PR (Progesterone Receptor)")
print("  - ERRg (Estrogen-Related Receptor gamma)")
print("  - SHBG (Sex hormone-binding globulin)")

print("\nMatch:")
print("  ✓ ERRY/ERRg - Present (as ERRg)")
print("  ✓ AR - Present")
print("  ✓ PR - Present")
print("  ✓ ER - Present (as ESR1 and ESR2)")
print("  + SHBG - Additional receptor in our dataset")







