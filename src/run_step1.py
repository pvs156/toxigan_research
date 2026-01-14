#!/usr/bin/env python3
"""
Stage 1: Protein Feature Extraction using ESM-2 embeddings.

Reads BindingDB TSV files and extracts amino acid sequence embeddings 
using the Facebook ESM-2 model.
"""
import os
import sys
import json
import time
import argparse
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from collections import defaultdict

import pandas as pd
import numpy as np
import torch
from transformers import EsmModel, EsmTokenizer
from tqdm import tqdm

# Add src to path
sys.path.append(str(Path(__file__).parent))
try:
    from .config import *
    from .utils_common import *
except ImportError:
    from config import *
    from utils_common import *

class ProteinFeatureExtractor:
    """Extract protein features using ESM-2 model."""
    
    def __init__(self, model_name: str = ESM2_MODEL_NAME, device: str = DEVICE):
        self.model_name = model_name
        self.device = device
        self.model = None
        self.tokenizer = None
        self.logger = None
        
    def load_model(self):
        """Load ESM-2 model and tokenizer."""
        self.logger.info(f"Loading ESM-2 model: {self.model_name}")
        
        self.tokenizer = EsmTokenizer.from_pretrained(self.model_name)
        self.model = EsmModel.from_pretrained(self.model_name)
        self.model.to(self.device)
        self.model.eval()
        
        self.logger.info(f"Model loaded on device: {self.device}")
    
    def extract_embedding(self, sequence: str) -> np.ndarray:
        """Extract mean-pooled embedding for a protein sequence."""
        if self.model is None:
            self.load_model()
        
        # Tokenize sequence
        inputs = self.tokenizer(sequence, return_tensors="pt", truncation=True, 
                               max_length=MAX_PROTEIN_LENGTH)
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        # Extract embeddings
        with torch.no_grad():
            outputs = self.model(**inputs)
            # Mean pool over sequence length (excluding special tokens)
            embeddings = outputs.last_hidden_state[0, 1:-1, :].mean(dim=0)
            
        return embeddings.cpu().numpy()
    
    def process_sequences(self, sequences: Dict[str, str], cache_dir: Path) -> Dict[str, str]:
        """
        Process multiple sequences with caching.
        
        Args:
            sequences: Dict mapping seq_hash -> sequence
            cache_dir: Directory for caching embeddings
            
        Returns:
            Dict mapping seq_hash -> embedding_file_path
        """
        cache_dir.mkdir(parents=True, exist_ok=True)
        embedding_paths = {}
        
        for seq_hash, sequence in tqdm(sequences.items(), desc="Processing sequences"):
            # Check cache first
            cache_file = cache_dir / f"{seq_hash}.npz"
            
            if cache_file.exists():
                self.logger.debug(f"Using cached embedding: {cache_file}")
                embedding_paths[seq_hash] = str(cache_file)
                continue
            
            try:
                # Extract embedding
                embedding = self.extract_embedding(sequence)
                
                # Save to cache
                np.savez_compressed(cache_file, embedding=embedding, 
                                  sequence=sequence, model=self.model_name)
                
                embedding_paths[seq_hash] = str(cache_file)
                self.logger.debug(f"Saved embedding: {cache_file}")
                
            except Exception as e:
                self.logger.error(f"Failed to process sequence {seq_hash}: {e}")
                continue
        
        return embedding_paths

def process_tsv_files(tsv_files: List[Path], output_dir: Path, logger: logging.Logger) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Process all TSV files to extract unique sequences and create pair index.
    
    Returns:
        (protein_manifest, pair_index)
    """
    logger.info(f"Processing {len(tsv_files)} TSV files")
    
    # Storage for unique sequences and pair mappings
    unique_sequences = {}  # seq_hash -> sequence
    pair_records = []      # List of pair mappings
    qc_stats = defaultdict(int)
    
    for tsv_file in tsv_files:
        logger.info(f"Processing: {tsv_file}")
        
        try:
            # Parse TSV file
            df = parse_tsv_robust(tsv_file)
            logger.info(f"Loaded {len(df)} records from {tsv_file}")
            
            # Check required columns
            if REQUIRED_PROTEIN_COLUMN not in df.columns:
                logger.error(f"Missing required column '{REQUIRED_PROTEIN_COLUMN}' in {tsv_file}")
                continue
            
            # Process each row
            for idx, row in df.iterrows():
                sequence = row.get(REQUIRED_PROTEIN_COLUMN, "")
                
                if pd.isna(sequence) or not sequence.strip():
                    qc_stats["missing_sequence"] += 1
                    pair_records.append({
                        "source_file": tsv_file.name,
                        "row_index": idx,
                        "seq_hash": None,
                        "qc_flag": "MISSING_SEQUENCE"
                    })
                    continue
                
                sequence = str(sequence).strip()
                
                # Validate sequence
                is_valid, qc_flag = validate_protein_sequence(sequence)
                
                if not is_valid:
                    qc_stats[qc_flag] += 1
                    
                    # Try to clean sequence if it has invalid characters
                    if qc_flag == QC_FLAGS["INVALID_CHARS"]:
                        cleaned_seq = clean_protein_sequence(sequence)
                        is_valid_cleaned, qc_flag_cleaned = validate_protein_sequence(cleaned_seq)
                        
                        if is_valid_cleaned:
                            sequence = cleaned_seq
                            qc_flag = QC_FLAGS["OK"]
                            qc_stats["cleaned_sequences"] += 1
                        else:
                            pair_records.append({
                                "source_file": tsv_file.name,
                                "row_index": idx,
                                "seq_hash": None,
                                "qc_flag": qc_flag
                            })
                            continue
                    else:
                        pair_records.append({
                            "source_file": tsv_file.name,
                            "row_index": idx,
                            "seq_hash": None,
                            "qc_flag": qc_flag
                        })
                        continue
                
                # Compute sequence hash
                seq_hash = compute_sequence_hash(sequence, ESM2_MODEL_NAME)
                
                # Store unique sequence
                if seq_hash not in unique_sequences:
                    unique_sequences[seq_hash] = sequence
                    qc_stats["unique_sequences"] += 1
                
                # Record pair mapping
                pair_records.append({
                    "source_file": tsv_file.name,
                    "row_index": idx,
                    "seq_hash": seq_hash,
                    "qc_flag": qc_flag
                })
                
                qc_stats["total_processed"] += 1
        
        except Exception as e:
            logger.error(f"Failed to process {tsv_file}: {e}")
            continue
    
    logger.info(f"QC Statistics: {dict(qc_stats)}")
    
    # Create protein manifest
    protein_records = []
    for seq_hash, sequence in unique_sequences.items():
        protein_records.append({
            "seq_hash": seq_hash,
            "sequence": sequence,
            "length": len(sequence),
            "model_name": ESM2_MODEL_NAME,
            "embedding_dim": ESM2_EMBEDDING_DIM,
            "embedding_path": None  # Will be filled after processing
        })
    
    protein_manifest = pd.DataFrame(protein_records)
    pair_index = pd.DataFrame(pair_records)
    
    # Save QC report
    save_qc_report(output_dir, dict(qc_stats), "Stage1_Protein_Extraction")
    
    return protein_manifest, pair_index

def main():
    parser = argparse.ArgumentParser(description="Stage 1: Protein Feature Extraction")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR,
                       help="Directory containing TSV files")
    parser.add_argument("--output-dir", type=Path, default=PROTEIN_OUTPUT_DIR,
                       help="Output directory")
    parser.add_argument("--model-name", type=str, default=ESM2_MODEL_NAME,
                       help="ESM-2 model name")
    parser.add_argument("--device", type=str, default="auto",
                       help="Device for model inference")
    
    args = parser.parse_args()
    
    # Set up
    set_random_seeds()
    create_output_directories()
    
    # Set device
    if args.device == "auto":
        args.device = "cuda" if torch.cuda.is_available() else "cpu"
    
    # Set up logging
    log_file = args.output_dir / "run_log.txt"
    logger = setup_logging(log_file)
    
    logger.info("=== Stage 1: Protein Feature Extraction ===")
    logger.info(f"Data directory: {args.data_dir}")
    logger.info(f"Output directory: {args.output_dir}")
    logger.info(f"Model: {args.model_name}")
    logger.info(f"Device: {args.device}")
    
    # Find TSV files
    tsv_files = list(args.data_dir.glob("*.tsv"))
    if not tsv_files:
        logger.error(f"No TSV files found in {args.data_dir}")
        return
    
    logger.info(f"Found {len(tsv_files)} TSV files: {[f.name for f in tsv_files]}")
    
    # Process TSV files
    start_time = time.time()
    protein_manifest, pair_index = process_tsv_files(tsv_files, args.output_dir, logger)
    
    logger.info(f"Found {len(protein_manifest)} unique protein sequences")
    logger.info(f"Created {len(pair_index)} pair mappings")
    
    # Extract embeddings
    logger.info("Extracting protein embeddings...")
    extractor = ProteinFeatureExtractor(args.model_name, args.device)
    extractor.logger = logger
    
    # Prepare sequences for processing
    sequences = dict(zip(protein_manifest['seq_hash'], protein_manifest['sequence']))
    
    # Process sequences
    embedding_paths = extractor.process_sequences(sequences, PROTEIN_CACHE_DIR)
    
    # Update protein manifest with embedding paths
    protein_manifest['embedding_path'] = protein_manifest['seq_hash'].map(embedding_paths)
    
    # Remove sequences without embeddings
    valid_mask = protein_manifest['embedding_path'].notna()
    protein_manifest = protein_manifest[valid_mask]
    
    logger.info(f"Successfully processed {len(protein_manifest)} sequences")
    
    # Save outputs
    protein_manifest_path = args.output_dir / "protein_manifest.parquet"
    pair_index_path = args.output_dir / "pair_index.parquet"
    
    protein_manifest.to_parquet(protein_manifest_path, index=False)
    pair_index.to_parquet(pair_index_path, index=False)
    
    logger.info(f"Saved protein manifest: {protein_manifest_path}")
    logger.info(f"Saved pair index: {pair_index_path}")
    
    # Summary
    end_time = time.time()
    runtime = end_time - start_time
    
    logger.info(f"=== Stage 1 Complete ===")
    logger.info(f"Runtime: {runtime:.2f} seconds")
    logger.info(f"Unique sequences: {len(protein_manifest)}")
    logger.info(f"Embedding dimension: {ESM2_EMBEDDING_DIM}")
    logger.info(f"Cache directory: {PROTEIN_CACHE_DIR}")

if __name__ == "__main__":
    main()
