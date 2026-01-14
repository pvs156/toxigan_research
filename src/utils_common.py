"""
Common utilities for the drug-receptor binding prediction pipeline.
"""
import os
import json
import logging
import hashlib
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime

try:
    from .config import *
except ImportError:
    from config import *

def setup_logging(log_file: Path, level: str = "INFO") -> logging.Logger:
    """Set up logging configuration."""
    logger = logging.getLogger(__name__)
    logger.setLevel(getattr(logging, level))
    
    # Create formatter
    formatter = logging.Formatter(LOG_FORMAT)
    
    # File handler
    fh = logging.FileHandler(log_file)
    fh.setLevel(getattr(logging, level))
    fh.setFormatter(formatter)
    
    # Console handler
    ch = logging.StreamHandler()
    ch.setLevel(getattr(logging, level))
    ch.setFormatter(formatter)
    
    logger.addHandler(fh)
    logger.addHandler(ch)
    
    return logger

def compute_sequence_hash(sequence: str, model_name: str = "") -> str:
    """Compute SHA-1 hash for protein sequence with model name."""
    content = f"{sequence}_{model_name}"
    return hashlib.sha1(content.encode()).hexdigest()

def compute_smiles_hash(smiles: str) -> str:
    """Compute SHA-1 hash for SMILES string."""
    return hashlib.sha1(smiles.encode()).hexdigest()

def validate_protein_sequence(sequence: str) -> Tuple[bool, str]:
    """
    Validate protein sequence.
    
    Returns:
        (is_valid, qc_flag)
    """
    if len(sequence) < MIN_PROTEIN_LENGTH:
        return False, QC_FLAGS["TOO_SHORT"]
    
    if len(sequence) > MAX_PROTEIN_LENGTH:
        return False, QC_FLAGS["TOO_LONG"]
    
    # Check for non-standard amino acids
    invalid_chars = set(sequence.upper()) - VALID_AA_CHARS
    if invalid_chars:
        return False, QC_FLAGS["INVALID_CHARS"]
    
    return True, QC_FLAGS["OK"]

def clean_protein_sequence(sequence: str) -> str:
    """Clean protein sequence by replacing non-standard residues with X."""
    cleaned = ""
    for char in sequence.upper():
        if char in VALID_AA_CHARS:
            cleaned += char
        else:
            cleaned += "X"  # Mask non-standard residues
    return cleaned

def parse_tsv_robust(file_path: Path) -> pd.DataFrame:
    """
    Robustly parse TSV files handling multiple spaces and encoding issues.
    """
    try:
        # Try different separators and encodings
        for sep in ['\t', '  ', ' ']:
            for encoding in ['utf-8', 'latin-1', 'cp1252']:
                try:
                    df = pd.read_csv(file_path, sep=sep, encoding=encoding, low_memory=False)
                    if len(df.columns) > 10:  # Reasonable number of columns for BindingDB
                        return df
                except:
                    continue
        
        # Fallback: manual parsing
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
        
        # Split on tabs first, then multiple spaces
        header = lines[0].strip().split('\t')
        if len(header) == 1:
            header = lines[0].strip().split('  ')
            header = [h.strip() for h in header if h.strip()]
        
        data = []
        for line in lines[1:]:
            if line.strip():
                row = line.strip().split('\t')
                if len(row) == 1:
                    row = line.strip().split('  ')
                    row = [r.strip() for r in row]
                data.append(row)
        
        df = pd.DataFrame(data, columns=header)
        return df
        
    except Exception as e:
        raise ValueError(f"Failed to parse TSV file {file_path}: {e}")

def extract_affinity_value(row: pd.Series) -> Optional[float]:
    """
    Extract the best available affinity value from Ki, Kd, IC50, EC50 columns.
    Convert to pAff = -log10(nM * 1e-9).
    """
    for col in AFFINITY_COLUMNS:
        if col in row and pd.notna(row[col]):
            try:
                # Handle various formats: "1.5", ">1000", "<0.1", etc.
                value_str = str(row[col]).strip()
                
                # Remove inequality signs
                value_str = value_str.replace('>', '').replace('<', '').replace('~', '')
                
                # Try to convert to float
                value_nm = float(value_str)
                
                # Convert nM to M, then to pAff
                value_m = value_nm * 1e-9
                pAff = -np.log10(value_m)
                
                return pAff
                
            except (ValueError, TypeError):
                continue
    
    return None

def save_qc_report(output_dir: Path, qc_stats: Dict[str, Any], stage_name: str):
    """Save QC report as JSON."""
    # Convert numpy types to native Python types for JSON serialization
    def convert_numpy_types(obj):
        if hasattr(obj, 'item'):  # numpy scalar
            return obj.item()
        elif isinstance(obj, dict):
            return {k: convert_numpy_types(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_numpy_types(v) for v in obj]
        else:
            return obj
    
    qc_report = {
        "stage": stage_name,
        "timestamp": datetime.now().isoformat(),
        "statistics": convert_numpy_types(qc_stats)
    }
    
    qc_file = output_dir / "qc_report.json"
    with open(qc_file, 'w') as f:
        json.dump(qc_report, f, indent=2)

def create_output_directories():
    """Create all necessary output directories."""
    dirs = [
        PROTEIN_OUTPUT_DIR,
        LIGAND_OUTPUT_DIR, 
        DATASET_OUTPUT_DIR,
        MODEL_OUTPUT_DIR,
        EVAL_OUTPUT_DIR,
        PROTEIN_CACHE_DIR,
        LIGAND_CACHE_DIR
    ]
    
    for dir_path in dirs:
        dir_path.mkdir(parents=True, exist_ok=True)

def set_random_seeds():
    """Set random seeds for reproducibility."""
    import random
    import torch
    
    random.seed(RANDOM_SEED)
    np.random.seed(RANDOM_SEED)
    torch.manual_seed(TORCH_SEED)
    
    if torch.cuda.is_available():
        torch.cuda.manual_seed(TORCH_SEED)
        torch.cuda.manual_seed_all(TORCH_SEED)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
