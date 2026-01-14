#!/usr/bin/env python3
"""Check if BindingDB dataset was used in training."""
import pandas as pd
from pathlib import Path

print("=" * 80)
print("CHECKING BINDINGDB DATASET USAGE")
print("=" * 80)

# Check if BindingDB training data exists
bindingdb_path = Path("outputs/bindingdb_training/samples.parquet")
print(f"\n1. BindingDB training data exists: {bindingdb_path.exists()}")

if bindingdb_path.exists():
    df_bd = pd.read_parquet(bindingdb_path)
    print(f"   BindingDB samples: {len(df_bd)}")
    print(f"   Columns: {list(df_bd.columns)[:10]}...")

# Check if it was included in combined dataset
all_sources_path = Path("data/interim/pair_features_all_sources.parquet")
print(f"\n2. Combined dataset exists: {all_sources_path.exists()}")

if all_sources_path.exists():
    df_all = pd.read_parquet(all_sources_path)
    print(f"   Total samples: {len(df_all)}")
    
    if 'source' in df_all.columns:
        sources = df_all['source'].value_counts()
        print(f"\n3. Data sources in combined dataset:")
        for source, count in sources.items():
            print(f"   - {source}: {count} samples ({count/len(df_all)*100:.1f}%)")
        
        if 'bindingdb' in sources.index:
            print("\n   [YES] BindingDB data WAS included in training!")
        else:
            print("\n   [NO] BindingDB data was NOT included in training")
    else:
        print("\n   ⚠ No 'source' column found - cannot determine data sources")

# Check what was actually used for training
train_data_path = Path("data/interim/pair_features_all_sources.parquet")
print(f"\n4. Final training dataset: {train_data_path.exists()}")

if train_data_path.exists():
    df_train = pd.read_parquet(train_data_path)
    print(f"   Samples used for training: {len(df_train)}")
    
    # Check if BindingDB samples are in there
    if 'source' in df_train.columns:
        if 'bindingdb' in df_train['source'].values:
            bd_count = (df_train['source'] == 'bindingdb').sum()
            print(f"   BindingDB samples in training: {bd_count}")
        else:
            print(f"   BindingDB samples in training: 0 [NOT USED]")

print("\n" + "=" * 80)

