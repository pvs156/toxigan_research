#!/usr/bin/env python3
"""
Drug-Hormone Interaction Data Preparation for HormoNet

This script fetches drug targets from ChEMBL and DrugBank, retrieves protein sequences
from UniProt, and generates CSV and FASTA files for HormoNet framework input.

Author: AI Assistant
Date: 2025-09-25
"""

import requests
import pandas as pd
import time
import json
import logging
from typing import List, Dict, Set, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path
import re
from tqdm import tqdm

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('drug_targets.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class DrugTarget:
    """Data class for drug target information"""
    drug_name: str
    target_name: str
    gene_symbol: str
    uniprot_id: str
    target_type: str
    activity_value: Optional[str]
    activity_type: Optional[str]
    source: str
    organism: str = "Homo sapiens"

@dataclass
class ProteinSequence:
    """Data class for protein sequence information"""
    uniprot_id: str
    sequence: str
    length: int
    reviewed: bool


class ChEMBLClient:
    """Client for ChEMBL REST API"""
    
    def __init__(self):
        self.base_url = "https://www.ebi.ac.uk/chembl/api/data"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'HormoNet-DataPrep/1.0',
            'Accept': 'application/json'
        })
    
    def search_drug_by_name(self, drug_name: str) -> Optional[str]:
        """Search for drug ChEMBL ID by name"""
        try:
            url = f"{self.base_url}/molecule/search"
            params = {
                'q': drug_name,
                'format': 'json',
                'limit': 10
            }
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            molecules = data.get('molecules', [])
            
            # Look for exact or close match
            for mol in molecules:
                pref_name = mol.get('pref_name', '') or ''
                pref_name = pref_name.lower()
                
                # Handle synonyms safely
                synonyms = mol.get('molecule_synonyms', [])
                if synonyms is None:
                    synonyms = []
                
                synonym_list = []
                for syn in synonyms:
                    if isinstance(syn, dict):
                        syn_name = syn.get('molecule_synonym', '') or syn.get('synonym', '') or ''
                    elif isinstance(syn, str):
                        syn_name = syn
                    else:
                        syn_name = str(syn) if syn else ''
                    synonym_list.append(syn_name.lower())
                
                if (drug_name.lower() == pref_name or 
                    drug_name.lower() in synonym_list or
                    any(drug_name.lower() in syn for syn in synonym_list if syn)):
                    return mol.get('molecule_chembl_id')
            
            # If no exact match, return first result
            if molecules:
                return molecules[0].get('molecule_chembl_id')
                
        except Exception as e:
            logger.warning(f"Error searching for drug {drug_name} in ChEMBL: {e}")
        
        return None
    
    def get_drug_targets(self, chembl_id: str) -> List[DrugTarget]:
        """Get targets for a drug from ChEMBL"""
        targets = []
        
        try:
            url = f"{self.base_url}/activity"
            params = {
                'molecule_chembl_id': chembl_id,
                'target_organism': 'Homo sapiens',
                'format': 'json',
                'limit': 1000
            }
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            activities = data.get('activities', [])
            
            seen_targets = set()
            
            for activity in activities:
                try:
                    target_chembl_id = activity.get('target_chembl_id')
                    if not target_chembl_id or target_chembl_id in seen_targets:
                        continue
                    
                    seen_targets.add(target_chembl_id)
                    
                    # Get target details
                    target_info = self._get_target_info(target_chembl_id)
                    if not target_info:
                        continue
                    
                    # Extract activity information
                    activity_value = None
                    activity_type = activity.get('standard_type')
                    if activity.get('standard_value') and activity.get('standard_units'):
                        activity_value = f"{activity_type} = {activity['standard_value']} {activity['standard_units']}"
                    
                    target = DrugTarget(
                        drug_name=self._get_drug_name_from_chembl_id(chembl_id),
                        target_name=target_info.get('pref_name', ''),
                        gene_symbol=self._extract_gene_symbol(target_info),
                        uniprot_id=self._extract_uniprot_id(target_info),
                        target_type=target_info.get('target_type', ''),
                        activity_value=activity_value,
                        activity_type=activity_type,
                        source='ChEMBL'
                    )
                    
                    if target.uniprot_id:
                        targets.append(target)
                        
                except Exception as e:
                    logger.warning(f"Error processing activity for {target_chembl_id}: {e}")
                    continue
            
        except Exception as e:
            logger.error(f"Error fetching targets for {chembl_id}: {e}")
        
        return targets
    
    def _get_target_info(self, target_chembl_id: str) -> Optional[Dict]:
        """Get detailed target information"""
        try:
            url = f"{self.base_url}/target/{target_chembl_id}"
            params = {'format': 'json'}
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            return response.json()
        except Exception as e:
            logger.warning(f"Error fetching target info for {target_chembl_id}: {e}")
            return None
    
    def _extract_uniprot_id(self, target_info: Dict) -> Optional[str]:
        """Extract UniProt ID from target information"""
        try:
            components = target_info.get('target_components', [])
            for component in components:
                accessions = component.get('target_component_xrefs', [])
                for accession in accessions:
                    if accession.get('xref_src_db') == 'UniProt':
                        return accession.get('xref_id')
        except Exception as e:
            logger.warning(f"Error extracting UniProt ID: {e}")
        return None
    
    def _extract_gene_symbol(self, target_info: Dict) -> str:
        """Extract gene symbol from target information"""
        try:
            components = target_info.get('target_components', [])
            for component in components:
                # Try to get gene symbol from component synonyms
                synonyms = component.get('target_component_synonyms', [])
                for synonym in synonyms:
                    if synonym.get('syn_type') == 'GENE_SYMBOL':
                        return synonym.get('component_synonym', '')
                
                # Fallback to description
                description = component.get('description', '')
                if description:
                    return description
            
            # Last fallback to target name
            return target_info.get('pref_name', '')
            
        except Exception as e:
            logger.warning(f"Error extracting gene symbol: {e}")
            return ''
    
    def _get_drug_name_from_chembl_id(self, chembl_id: str) -> str:
        """Get drug name from ChEMBL ID"""
        try:
            url = f"{self.base_url}/molecule/{chembl_id}"
            params = {'format': 'json'}
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            return data.get('pref_name', chembl_id)
        except Exception:
            return chembl_id


class UniProtClient:
    """Client for UniProt REST API"""
    
    def __init__(self):
        self.base_url = "https://rest.uniprot.org"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'HormoNet-DataPrep/1.0'
        })
    
    def get_protein_sequence(self, uniprot_id: str) -> Optional[ProteinSequence]:
        """Get protein sequence from UniProt"""
        try:
            # First, get protein information
            url = f"{self.base_url}/uniprotkb/{uniprot_id}"
            params = {'format': 'json'}
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            
            # Extract sequence information
            sequence = data.get('sequence', {}).get('value', '')
            length = data.get('sequence', {}).get('length', 0)
            reviewed = data.get('entryType') == 'UniProtKB reviewed (Swiss-Prot)'
            
            # Filter criteria
            if length < 50:
                logger.warning(f"Sequence too short for {uniprot_id}: {length} amino acids")
                return None
            
            organism = data.get('organism', {}).get('scientificName', '')
            if organism != 'Homo sapiens':
                logger.warning(f"Non-human protein {uniprot_id}: {organism}")
                return None
            
            return ProteinSequence(
                uniprot_id=uniprot_id,
                sequence=sequence,
                length=length,
                reviewed=reviewed
            )
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                logger.warning(f"UniProt entry not found: {uniprot_id}")
            else:
                logger.error(f"HTTP error fetching {uniprot_id}: {e}")
        except Exception as e:
            logger.error(f"Error fetching sequence for {uniprot_id}: {e}")
        
        return None
    
    def get_sequences_batch(self, uniprot_ids: List[str]) -> Dict[str, ProteinSequence]:
        """Get multiple protein sequences with rate limiting"""
        sequences = {}
        
        for uniprot_id in tqdm(uniprot_ids, desc="Fetching protein sequences"):
            sequence = self.get_protein_sequence(uniprot_id)
            if sequence:
                sequences[uniprot_id] = sequence
            
            # Rate limiting
            time.sleep(0.1)
        
        return sequences


class DrugTargetProcessor:
    """Main processor for drug target data preparation"""
    
    def __init__(self, drugbank_api_key: Optional[str] = None):
        self.chembl_client = ChEMBLClient()
        self.uniprot_client = UniProtClient()
        self.drugbank_api_key = drugbank_api_key
        
    def process_drugs(self, drug_names: List[str]) -> Tuple[pd.DataFrame, Dict[str, ProteinSequence]]:
        """Process list of drugs and return targets dataframe and sequences"""
        logger.info(f"Processing {len(drug_names)} drugs: {', '.join(drug_names)}")
        
        all_targets = []
        
        # Process each drug
        for drug_name in tqdm(drug_names, desc="Processing drugs"):
            logger.info(f"Processing drug: {drug_name}")
            
            # Get targets from ChEMBL
            chembl_targets = self._get_chembl_targets(drug_name)
            all_targets.extend(chembl_targets)
            
            # Add small delay between drug requests
            time.sleep(0.5)
        
        # Create DataFrame
        df = self._create_targets_dataframe(all_targets)
        
        # Get unique UniProt IDs
        uniprot_ids = df['UniProt ID'].dropna().unique().tolist()
        logger.info(f"Found {len(uniprot_ids)} unique UniProt IDs")
        
        # Fetch protein sequences
        sequences = self.uniprot_client.get_sequences_batch(uniprot_ids)
        logger.info(f"Retrieved {len(sequences)} protein sequences")
        
        # Filter dataframe to only include entries with valid sequences
        valid_uniprot_ids = set(sequences.keys())
        df_filtered = df[df['UniProt ID'].isin(valid_uniprot_ids)].copy()
        
        logger.info(f"Final dataset: {len(df_filtered)} drug-target pairs with sequences")
        
        return df_filtered, sequences
    
    def _get_chembl_targets(self, drug_name: str) -> List[DrugTarget]:
        """Get targets for a drug from ChEMBL"""
        targets = []
        
        try:
            # Search for drug in ChEMBL
            chembl_id = self.chembl_client.search_drug_by_name(drug_name)
            if not chembl_id:
                logger.warning(f"Drug not found in ChEMBL: {drug_name}")
                return targets
            
            logger.info(f"Found ChEMBL ID for {drug_name}: {chembl_id}")
            
            # Get targets
            targets = self.chembl_client.get_drug_targets(chembl_id)
            logger.info(f"Found {len(targets)} targets for {drug_name} in ChEMBL")
            
        except Exception as e:
            logger.error(f"Error processing {drug_name} with ChEMBL: {e}")
        
        return targets
    
    def _create_targets_dataframe(self, targets: List[DrugTarget]) -> pd.DataFrame:
        """Create pandas DataFrame from targets list"""
        data = []
        
        for target in targets:
            data.append({
                'Drug': target.drug_name,
                'Target Name': target.target_name,
                'Gene': target.gene_symbol,
                'UniProt ID': target.uniprot_id,
                'Target Type': target.target_type,
                'Activity': target.activity_value if target.activity_value else 'n/a',
                'Source': target.source
            })
        
        df = pd.DataFrame(data)
        
        # Remove duplicates based on Drug, UniProt ID combination
        df = df.drop_duplicates(subset=['Drug', 'UniProt ID'], keep='first')
        
        return df
    
    def save_outputs(self, df: pd.DataFrame, sequences: Dict[str, ProteinSequence], 
                    csv_file: str = 'drug_targets.csv', fasta_file: str = 'drug_targets.fasta'):
        """Save CSV and FASTA outputs"""
        
        # Save CSV
        df.to_csv(csv_file, index=False)
        logger.info(f"Saved CSV file: {csv_file}")
        
        # Save FASTA
        with open(fasta_file, 'w') as f:
            for _, row in df.iterrows():
                uniprot_id = row['UniProt ID']
                if uniprot_id in sequences:
                    sequence_obj = sequences[uniprot_id]
                    header = f">{row['Drug']}|{row['Gene']}|{uniprot_id}"
                    f.write(f"{header}\n")
                    
                    # Write sequence in 80-character lines
                    sequence = sequence_obj.sequence
                    for i in range(0, len(sequence), 80):
                        f.write(f"{sequence[i:i+80]}\n")
        
        logger.info(f"Saved FASTA file: {fasta_file}")


def main():
    """Main function"""
    # Sample drug list as specified in requirements
    drug_names = ["Aspirin", "Celecoxib", "Diclofenac", "Ibuprofen", "Naproxen"]
    
    # Initialize processor
    processor = DrugTargetProcessor()
    
    try:
        # Process drugs
        df, sequences = processor.process_drugs(drug_names)
        
        # Save outputs
        processor.save_outputs(df, sequences)
        
        # Print summary
        print("\n" + "="*60)
        print("DRUG TARGET DATA PREPARATION COMPLETE")
        print("="*60)
        print(f"Total drug-target pairs: {len(df)}")
        print(f"Unique drugs: {df['Drug'].nunique()}")
        print(f"Unique targets: {df['UniProt ID'].nunique()}")
        print(f"Protein sequences retrieved: {len(sequences)}")
        print("\nFiles generated:")
        print("- drug_targets.csv (structured data)")
        print("- drug_targets.fasta (protein sequences)")
        print("- drug_targets.log (processing log)")
        
        # Show sample of results
        print("\nSample results:")
        print(df.head(10).to_string(index=False))
        
    except Exception as e:
        logger.error(f"Error in main processing: {e}")
        raise


if __name__ == "__main__":
    main()
