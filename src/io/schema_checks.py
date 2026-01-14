import pandas as pd
from .file_paths import ESR_PAIRS, SMILES

def assert_esr_pairs_schema():
    df = pd.read_csv(ESR_PAIRS)
    req = ["Receptor_Gene","Receptor_UniProt","Drug","Target_Gene","Target_UniProt"]
    missing = [c for c in req if c not in df.columns]
    assert not missing, f"ESR pairs missing cols: {missing}"
    assert df[["Receptor_Gene","Receptor_UniProt","Drug","Target_UniProt"]].isna().sum().sum()==0

def assert_smiles_schema():
    df = pd.read_csv(SMILES)
    req = ["drug","smiles"]
    missing = [c for c in req if c not in df.columns]
    assert not missing, f"smiles_drugs.csv missing cols: {missing}"
    assert df["drug"].str.isupper().all(), "Drug names must be uppercase (ASPIRIN, etc.)"

if __name__ == "__main__":
    assert_esr_pairs_schema()
    assert_smiles_schema()
    print("Schema checks passed.")


