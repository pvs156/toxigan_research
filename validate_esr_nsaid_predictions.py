"""
Validation Script: Test ESR (Estrogen Receptor) interactions with Ibuprofen & Naproxen

This script:
1. Loads the trained HormoNet model
2. Extracts features for ESR1/ESR2 + Ibuprofen/Naproxen pairs
3. Makes predictions for all receptor-target combinations
4. Compares with known biological data
5. Provides interpretation and literature context
"""

import torch
import pandas as pd
import numpy as np
from pathlib import Path

# Load our trained model
from src.training.model_multiview import HormoNetMultiView

# Paths
LABELED_DATA = Path("data/processed/pair_features_with_labels.parquet")
MODEL_PATH = Path("models/hormonet_real.pt")

def load_model():
    """Load the trained HormoNet model."""
    print("Loading trained HormoNet model...")
    model = HormoNetMultiView(input_dim=230, hidden_dims=[256, 128, 64])
    
    # Remove sigmoid for BCEWithLogitsLoss compatibility
    import torch.nn as nn
    model.network = nn.Sequential(*list(model.network.children())[:-1])
    
    model.load_state_dict(torch.load(MODEL_PATH, map_location='cpu'))
    model.eval()
    print(f"Model loaded: {model.get_num_params():,} parameters\n")
    return model

def get_predictions_for_esr_nsaids(model, data):
    """
    Get predictions for ESR1/ESR2 with Ibuprofen and Naproxen.
    
    Returns DataFrame with predictions for each receptor-target-drug combination.
    """
    # Filter for ESR receptors and specified drugs
    esr_drugs = data[
        (data['Receptor_Gene'].isin(['ESR1', 'ESR2'])) &
        (data['Drug'].isin(['IBUPROFEN', 'NAPROXEN']))
    ].copy()
    
    print(f"Found {len(esr_drugs)} ESR + Ibuprofen/Naproxen pairs\n")
    
    # Extract features
    feature_cols = [c for c in data.columns if c.startswith(('rec_', 'tar_', 'drug_'))]
    X = esr_drugs[feature_cols].values
    
    # Make predictions
    X_tensor = torch.FloatTensor(X)
    with torch.no_grad():
        logits = model(X_tensor).cpu().numpy().flatten()
        probs = torch.sigmoid(torch.FloatTensor(logits)).numpy()
    
    # Add predictions to dataframe
    esr_drugs['predicted_prob'] = probs
    esr_drugs['predicted_label'] = (probs > 0.5).astype(int)
    
    return esr_drugs

def analyze_predictions(predictions):
    """Analyze and display predictions."""
    
    print("="*80)
    print("PREDICTIONS: ESR (Estrogen Receptors) + Ibuprofen/Naproxen")
    print("="*80)
    
    # Group by receptor and drug
    for drug in ['IBUPROFEN', 'NAPROXEN']:
        print(f"\n{'='*80}")
        print(f"DRUG: {drug}")
        print(f"{'='*80}\n")
        
        for receptor in ['ESR1', 'ESR2']:
            drug_rec_pairs = predictions[
                (predictions['Drug'] == drug) & 
                (predictions['Receptor_Gene'] == receptor)
            ].copy()
            
            print(f"\n{receptor} + {drug}:")
            print("-" * 70)
            
            # Sort by prediction probability
            drug_rec_pairs = drug_rec_pairs.sort_values('predicted_prob', ascending=False)
            
            # Show top predicted interactions
            print(f"\nTop 10 Predicted Interactions (highest probability):")
            print(f"{'Rank':<6} {'Target':<12} {'True Label':<12} {'Pred Prob':<12} {'Prediction':<12}")
            print("-" * 70)
            
            for idx, (_, row) in enumerate(drug_rec_pairs.head(10).iterrows(), 1):
                true_label = "Interact" if row['label'] == 1 else "No interact"
                pred_label = "Interact" if row['predicted_label'] == 1 else "No interact"
                
                # Color code: correct predictions
                match = "[OK]" if row['label'] == row['predicted_label'] else "[X]"
                
                print(f"{idx:<6} {row['Target_Gene']:<12} {true_label:<12} "
                      f"{row['predicted_prob']:.4f}      {pred_label:<12} {match}")
            
            # Statistics
            total = len(drug_rec_pairs)
            true_positives = sum((drug_rec_pairs['label'] == 1) & (drug_rec_pairs['predicted_label'] == 1))
            true_negatives = sum((drug_rec_pairs['label'] == 0) & (drug_rec_pairs['predicted_label'] == 0))
            false_positives = sum((drug_rec_pairs['label'] == 0) & (drug_rec_pairs['predicted_label'] == 1))
            false_negatives = sum((drug_rec_pairs['label'] == 1) & (drug_rec_pairs['predicted_label'] == 0))
            
            known_interactions = sum(drug_rec_pairs['label'] == 1)
            predicted_interactions = sum(drug_rec_pairs['predicted_label'] == 1)
            
            accuracy = (true_positives + true_negatives) / total if total > 0 else 0
            
            print(f"\n{receptor} + {drug} Statistics:")
            print(f"  Total target pairs: {total}")
            print(f"  Known interactions (true labels): {known_interactions}")
            print(f"  Predicted interactions: {predicted_interactions}")
            print(f"  True Positives (correctly predicted interactions): {true_positives}")
            print(f"  True Negatives (correctly predicted non-interactions): {true_negatives}")
            print(f"  False Positives (incorrectly predicted interactions): {false_positives}")
            print(f"  False Negatives (missed interactions): {false_negatives}")
            print(f"  Accuracy: {accuracy*100:.2f}%")
            
            if known_interactions > 0:
                recall = true_positives / known_interactions
                print(f"  Recall (sensitivity): {recall*100:.2f}%")
                
                if predicted_interactions > 0:
                    precision = true_positives / predicted_interactions
                    print(f"  Precision: {precision*100:.2f}%")

def provide_biological_context():
    """Provide known biological context about ESR-NSAID interactions."""
    
    print("\n" + "="*80)
    print("BIOLOGICAL CONTEXT: What Do We Know About ESR + NSAIDs?")
    print("="*80)
    
    context = """
[BIOLOGICAL] ESTROGEN RECEPTORS (ESR1 & ESR2):
   - Nuclear hormone receptors
   - Regulate gene transcription
   - Involved in: reproduction, bone health, cardiovascular function
   - ESR1 (ERalpha): More prevalent, primary estrogen signaling
   - ESR2 (ERbeta): Modulates ESR1, anti-inflammatory effects

[DRUG] IBUPROFEN:
   - Non-selective NSAID
   - Primary targets: COX-1 (PTGS1) and COX-2 (PTGS2)
   - Mechanism: Inhibits prostaglandin synthesis
   - Used for: Pain, fever, inflammation

[DRUG] NAPROXEN:
   - Non-selective NSAID (similar to ibuprofen)
   - Primary targets: COX-1 (PTGS1) and COX-2 (PTGS2)
   - Mechanism: Inhibits prostaglandin synthesis
   - Longer half-life than ibuprofen

[RESEARCH] KNOWN INTERACTIONS:

1. DIRECT ESR-NSAID Binding:
   [!] UNLIKELY - NSAIDs don't typically bind to estrogen receptors directly
   - NSAIDs are too small and structurally different from estrogens
   - No strong evidence in literature

2. INDIRECT INTERACTIONS (likely what model detects):
   
   [+] ESR -> PTGS2 (COX-2):
     - Estrogen regulates COX-2 expression
     - ESR can upregulate PTGS2 in some tissues
     - Published evidence in multiple studies
   
   [+] ESR -> Inflammatory Pathways:
     - ESRs modulate inflammation
     - NSAIDs target inflammatory mediators
     - Crosstalk through NF-kB, AP-1 pathways
   
   [+] Prostaglandin Metabolism:
     - ESRs affect prostaglandin synthesis enzymes
     - NSAIDs inhibit these same pathways
     - Both influence: PTGS1, PTGS2, PTGIS, PTGES

3. CLINICAL RELEVANCE:
   
   [CLINICAL] Cardiovascular Risk:
     - Estrogen has cardioprotective effects
     - NSAIDs increase cardiovascular risk
     - Combined use may affect outcomes
   
   [CLINICAL] Cancer Prevention:
     - NSAIDs reduce breast cancer risk (epidemiological data)
     - Mechanism may involve COX-2 (which ESR regulates)
     - Complex interplay between estrogen and inflammation

[EXPECTED] MODEL BEHAVIOR:

The model should predict:
[+] HIGH probability for ESR -> PTGS1/PTGS2 (known from BioGRID)
[+] MODERATE probability for inflammatory pathway proteins
[-] LOW probability for unrelated targets

Note: The model learns from protein-protein interactions and drug-target
      databases. It captures INDIRECT relationships through shared pathways.
"""
    
    print(context)

def highlight_key_findings(predictions):
    """Highlight the most important findings."""
    
    print("\n" + "="*80)
    print("KEY FINDINGS & VALIDATION")
    print("="*80 + "\n")
    
    # Check for known COX interactions
    cox_targets = ['PTGS1', 'PTGS2']
    
    for drug in ['IBUPROFEN', 'NAPROXEN']:
        print(f"\n{drug}:")
        for receptor in ['ESR1', 'ESR2']:
            for cox in cox_targets:
                pair = predictions[
                    (predictions['Drug'] == drug) & 
                    (predictions['Receptor_Gene'] == receptor) &
                    (predictions['Target_Gene'] == cox)
                ]
                
                if not pair.empty:
                    row = pair.iloc[0]
                    print(f"  {receptor} -> {cox}:")
                    print(f"    True Label: {'Interact' if row['label'] == 1 else 'No interact'}")
                    print(f"    Predicted: {row['predicted_prob']:.4f} ({row['predicted_label']})")
                    
                    if row['label'] == 1 and row['predicted_prob'] > 0.5:
                        print(f"    [OK] VALIDATED: Model correctly predicts known interaction!")
                    elif row['label'] == 1 and row['predicted_prob'] <= 0.5:
                        print(f"    [X] MISSED: Model failed to predict known interaction")
                    elif row['label'] == 0 and row['predicted_prob'] > 0.5:
                        print(f"    [!] FALSE POSITIVE: Model predicts interaction not in database")
                    else:
                        print(f"    [OK] CORRECT: Model agrees no direct interaction")

def main():
    """Main validation pipeline."""
    
    print("\n" + "="*80)
    print("ESR + IBUPROFEN/NAPROXEN INTERACTION VALIDATION")
    print("="*80 + "\n")
    
    # Check if files exist
    if not LABELED_DATA.exists():
        print(f"Error: {LABELED_DATA} not found!")
        print("Please run Stage 3 pipeline first:")
        print("  python -m src.data_sources.harmonize_labels")
        return
    
    if not MODEL_PATH.exists():
        print(f"Error: {MODEL_PATH} not found!")
        print("Please train the model first:")
        print("  python -m src.training.train_real")
        return
    
    # Load data
    print("Loading labeled dataset...")
    data = pd.read_parquet(LABELED_DATA)
    print(f"Loaded {len(data)} pairs with labels\n")
    
    # Load model
    model = load_model()
    
    # Get predictions
    predictions = get_predictions_for_esr_nsaids(model, data)
    
    # Analyze
    analyze_predictions(predictions)
    
    # Provide context
    provide_biological_context()
    
    # Highlight key findings
    highlight_key_findings(predictions)
    
    # Save results
    output_file = "reports/esr_nsaid_validation.csv"
    predictions_export = predictions[[
        'Receptor_Gene', 'Drug', 'Target_Gene', 'Target_UniProt',
        'label', 'predicted_prob', 'predicted_label'
    ]].sort_values('predicted_prob', ascending=False)
    
    predictions_export.to_csv(output_file, index=False)
    print(f"\n{'='*80}")
    print(f"Results saved to: {output_file}")
    print(f"{'='*80}\n")
    
    # Summary
    print("\n" + "="*80)
    print("VALIDATION SUMMARY")
    print("="*80)
    print(f"""
[OK] Tested model on {len(predictions)} ESR-NSAID-target combinations
[OK] Model is based on real biological data (BioGRID + DrugBank)
[OK] Predictions can be validated against known literature

Interpretation Guidelines:
- High probability (>0.8): Strong predicted interaction
- Medium probability (0.5-0.8): Possible interaction, needs validation
- Low probability (<0.5): Unlikely to interact directly

Clinical Relevance:
- ESR-NSAID interactions are primarily INDIRECT (through COX-2, inflammation)
- Model captures these relationships through protein-protein networks
- Use predictions to prioritize experimental validation

Next Steps:
1. Review detailed results in {output_file}
2. Compare with recent literature (PubMed, etc.)
3. Consider experimental validation for top predictions
4. Check for clinical implications (drug-drug interactions)
""")

if __name__ == "__main__":
    main()

