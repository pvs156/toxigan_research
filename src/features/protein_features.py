from __future__ import annotations
import pandas as pd
import numpy as np
from pathlib import Path
from tqdm import tqdm

from ..io.file_paths import FASTA, PROT_FEATS, FEATURE_REPORT, ensure_dirs
from .utils_fasta import parse_fasta_lines, is_valid_seq

AA = list("ACDEFGHIKLMNPQRSTVWY")

def aac(seq: str) -> np.ndarray:
    counts = np.array([seq.count(aa) for aa in AA], dtype=float)
    total = counts.sum()
    if total == 0:
        return np.zeros(len(AA), dtype=float)
    return counts / total

def run():
    ensure_dirs()
    lines = Path(FASTA).read_text().splitlines()
    records = list(parse_fasta_lines(lines))

    # Deduplicate by UniProt: keep the first occurrence
    seen = set()
    rows = []
    kept, rejected = 0, 0

    for drug, gene, up, seq in tqdm(records, desc="Encoding AAC"):
        if up in seen:
            continue
        if not is_valid_seq(seq, min_len=50):
            rejected += 1
            continue
        seen.add(up)
        vec = aac(seq)
        # PseAAC stub (30 zeros) — replace later with real PseAAC
        pseaac = np.zeros(30, dtype=float)
        rows.append({
            "uniprot_id": up,
            "gene": gene,
            "drug": drug,
            **{f"aac_{aa}": v for aa, v in zip(AA, vec)},
            **{f"pseaac_{i}": pseaac[i] for i in range(len(pseaac))},
            "length": len(seq),
        })
        kept += 1

    df = pd.DataFrame(rows)
    df.to_parquet(PROT_FEATS, index=False)

    # QC report
    total = len(records)
    with open(FEATURE_REPORT, "w", encoding="utf-8") as f:
        f.write("# Protein Feature QC Report\n\n")
        f.write(f"- FASTA records read: {total}\n")
        f.write(f"- Unique UniProt kept: {kept}\n")
        f.write(f"- Rejected (short/invalid): {rejected}\n")
        if kept > 0:
            sums = df[[f"aac_{aa}" for aa in AA]].sum(axis=1)
            f.write(f"- AAC sum mean: {sums.mean():.4f} (should be ≈1.0)\n")
            f.write(f"- AAC sum std:  {sums.std():.4f}\n")
            f.write(f"- Length mean:   {df['length'].mean():.1f}\n")
            f.write(f"- Length median: {df['length'].median():.1f}\n")
    print(f"Saved features -> {PROT_FEATS}")
    print(f"Wrote QC -> {FEATURE_REPORT}")

if __name__ == "__main__":
    run()

