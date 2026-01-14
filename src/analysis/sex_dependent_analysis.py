#!/usr/bin/env python3
"""
Phase 3: Sex-Dependent Analysis

Compute disproportionity metrics and generate visualizations for sex-dependent
binding affinity analysis (Male: AR vs Female: ESR1/ESR2).
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import json
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, List, Tuple

# Add src to path
sys.path.append(str(Path(__file__).parent.parent))
from utils_common import setup_logging

def load_all_predictions(ar_file: Path, esr_file: Path, acetaminophen_esr_file: Path = None) -> pd.DataFrame:
    """Load all predictions from different sources."""
    
    # Load AR predictions
    ar_df = pd.read_csv(ar_file)
    
    # Load ESR predictions
    esr_df = pd.read_csv(esr_file)
    
    # Load acetaminophen ESR predictions if provided
    if acetaminophen_esr_file and acetaminophen_esr_file.exists():
        acetaminophen_df = pd.read_csv(acetaminophen_esr_file)
        # Combine with ESR predictions (avoid duplicates)
        esr_df = pd.concat([esr_df, acetaminophen_df]).drop_duplicates(subset=['Drug', 'Receptor'])
    
    # Combine all predictions
    all_predictions = pd.concat([ar_df, esr_df], ignore_index=True)
    
    return all_predictions

def compute_disproportionity_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Compute disproportionity metrics for each drug."""
    
    metrics = []
    
    for drug in df['Drug'].unique():
        drug_data = df[df['Drug'] == drug].copy()
        
        # Separate by sex
        male_data = drug_data[drug_data['Receptor'] == 'AR']
        female_data = drug_data[drug_data['Receptor'].isin(['ESR1', 'ESR2'])]
        
        # Get pAff values
        male_paff = male_data['Predicted_pAff'].values
        female_paff = female_data['Predicted_pAff'].values
        
        if len(male_paff) == 0 or len(female_paff) == 0:
            continue
        
        # Compute metrics
        male_max = np.max(male_paff)
        male_min = np.min(male_paff)
        male_mean = np.mean(male_paff)
        male_std = np.std(male_paff)
        
        female_max = np.max(female_paff)
        female_min = np.min(female_paff)
        female_mean = np.mean(female_paff)
        female_std = np.std(female_paff)
        
        all_paff = np.concatenate([male_paff, female_paff])
        all_mean = np.mean(all_paff)
        
        # Disproportionity Score
        if all_mean != 0:
            disproportionity = abs(male_max - female_max) / abs(all_mean)
        else:
            disproportionity = abs(male_max - female_max)
        
        # Sex Ratio
        if female_max != 0:
            sex_ratio = male_max / female_max
        else:
            sex_ratio = np.inf if male_max > 0 else 0
        
        # Range Difference
        male_range = male_max - male_min
        female_range = female_max - female_min
        range_diff = male_range - female_range
        
        # Coefficient of Variation
        cv_male = (male_std / abs(male_mean)) if male_mean != 0 else 0
        cv_female = (female_std / abs(female_mean)) if female_mean != 0 else 0
        disproportionity_cv = abs(cv_male - cv_female)
        
        # Absolute difference
        abs_diff = abs(male_max - female_max)
        
        metrics.append({
            'Drug': drug,
            'Male_Max_pAff': male_max,
            'Male_Min_pAff': male_min,
            'Male_Mean_pAff': male_mean,
            'Male_Std_pAff': male_std,
            'Female_Max_pAff': female_max,
            'Female_Min_pAff': female_min,
            'Female_Mean_pAff': female_mean,
            'Female_Std_pAff': female_std,
            'Disproportionity_Score': disproportionity,
            'Sex_Ratio': sex_ratio,
            'Range_Difference': range_diff,
            'Disproportionity_CV': disproportionity_cv,
            'Absolute_Difference': abs_diff
        })
    
    metrics_df = pd.DataFrame(metrics)
    
    # Sort by disproportionity score (descending)
    metrics_df = metrics_df.sort_values('Disproportionity_Score', ascending=False)
    
    return metrics_df

def create_heatmap(df: pd.DataFrame, output_path: Path):
    """Create heatmap of drug vs hormone binding affinities."""
    
    # Pivot table: Drug × Receptor
    pivot_df = df.pivot_table(
        index='Drug',
        columns='Receptor',
        values='Predicted_pAff',
        aggfunc='mean'
    )
    
    # Reorder columns: AR (Male), ESR1, ESR2 (Female)
    if 'AR' in pivot_df.columns:
        pivot_df = pivot_df[['AR', 'ESR1', 'ESR2']]
    
    # Create heatmap
    plt.figure(figsize=(10, 8))
    sns.heatmap(
        pivot_df,
        annot=True,
        fmt='.3f',
        cmap='RdYlBu_r',
        center=0,
        cbar_kws={'label': 'Predicted pAff'},
        linewidths=0.5,
        linecolor='gray'
    )
    plt.title('Drug-Hormone Binding Affinity Heatmap\n(Male: AR, Female: ESR1/ESR2)', fontsize=14, fontweight='bold')
    plt.xlabel('Receptor', fontsize=12)
    plt.ylabel('Drug', fontsize=12)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()

def create_disproportionity_bar_chart(metrics_df: pd.DataFrame, output_path: Path):
    """Create bar chart of disproportionity scores."""
    
    plt.figure(figsize=(12, 6))
    bars = plt.bar(range(len(metrics_df)), metrics_df['Disproportionity_Score'], color='steelblue')
    plt.xlabel('Drug', fontsize=12)
    plt.ylabel('Disproportionity Score', fontsize=12)
    plt.title('Sex-Dependent Disproportionity Scores by Drug', fontsize=14, fontweight='bold')
    plt.xticks(range(len(metrics_df)), metrics_df['Drug'], rotation=45, ha='right')
    plt.grid(axis='y', alpha=0.3)
    
    # Add value labels on bars
    for i, (bar, val) in enumerate(zip(bars, metrics_df['Disproportionity_Score'])):
        plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                f'{val:.3f}', ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()

def create_scatter_plot(metrics_df: pd.DataFrame, output_path: Path):
    """Create scatter plot: Male pAff vs Female pAff."""
    
    plt.figure(figsize=(10, 8))
    scatter = plt.scatter(
        metrics_df['Female_Max_pAff'],
        metrics_df['Male_Max_pAff'],
        s=100,
        alpha=0.6,
        c=metrics_df['Disproportionity_Score'],
        cmap='viridis',
        edgecolors='black',
        linewidths=1
    )
    
    # Add drug labels
    for i, row in metrics_df.iterrows():
        plt.annotate(
            row['Drug'],
            (row['Female_Max_pAff'], row['Male_Max_pAff']),
            fontsize=8,
            ha='center',
            va='bottom'
        )
    
    # Add diagonal line (equal binding)
    min_val = min(metrics_df['Female_Max_pAff'].min(), metrics_df['Male_Max_pAff'].min())
    max_val = max(metrics_df['Female_Max_pAff'].max(), metrics_df['Male_Max_pAff'].max())
    plt.plot([min_val, max_val], [min_val, max_val], 'r--', alpha=0.5, label='Equal Binding')
    
    plt.xlabel('Female Hormone pAff (ESR1/ESR2 Max)', fontsize=12)
    plt.ylabel('Male Hormone pAff (AR Max)', fontsize=12)
    plt.title('Male vs Female Hormone Binding Affinities', fontsize=14, fontweight='bold')
    plt.colorbar(scatter, label='Disproportionity Score')
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()

def create_summary_report(df: pd.DataFrame, metrics_df: pd.DataFrame, output_path: Path):
    """Create summary report in JSON format."""
    
    report = {
        'summary': {
            'total_drugs': len(metrics_df),
            'total_predictions': len(df),
            'receptors': ['AR', 'ESR1', 'ESR2'],
            'male_receptor': 'AR',
            'female_receptors': ['ESR1', 'ESR2']
        },
        'drug_statistics': metrics_df.to_dict('records'),
        'overall_statistics': {
            'mean_disproportionity': float(metrics_df['Disproportionity_Score'].mean()),
            'std_disproportionity': float(metrics_df['Disproportionity_Score'].std()),
            'max_disproportionity': float(metrics_df['Disproportionity_Score'].max()),
            'min_disproportionity': float(metrics_df['Disproportionity_Score'].min()),
            'mean_sex_ratio': float(metrics_df['Sex_Ratio'].replace([np.inf, -np.inf], np.nan).mean()),
            'mean_absolute_diff': float(metrics_df['Absolute_Difference'].mean())
        },
        'top_disproportionity_drugs': metrics_df.head(5)[['Drug', 'Disproportionity_Score']].to_dict('records')
    }
    
    with open(output_path, 'w') as f:
        json.dump(report, f, indent=2)
    
    return report

def main():
    """Main execution function."""
    
    output_dir = Path("outputs/phase3_sex_analysis")
    output_dir.mkdir(parents=True, exist_ok=True)
    viz_dir = output_dir / "visualizations"
    viz_dir.mkdir(parents=True, exist_ok=True)
    
    log_file = output_dir / "phase3_log.txt"
    logger = setup_logging(log_file)
    
    logger.info("=" * 70)
    logger.info("PHASE 3: SEX-DEPENDENT ANALYSIS")
    logger.info("=" * 70)
    
    try:
        # Load all predictions
        logger.info("Loading predictions...")
        ar_file = Path("outputs/phase2_ar/all_drugs_vs_ar_predictions.csv")
        esr_file = Path("outputs/all_drugs_vs_esr/all_drugs_vs_esr_predictions.csv")
        acetaminophen_esr_file = Path("outputs/phase1_acetaminophen/acetaminophen_predictions.csv")
        
        all_predictions = load_all_predictions(ar_file, esr_file, acetaminophen_esr_file)
        logger.info(f"Loaded {len(all_predictions)} total predictions")
        
        # Save combined predictions
        combined_file = output_dir / "all_predictions_combined.csv"
        all_predictions.to_csv(combined_file, index=False)
        logger.info(f"Saved combined predictions to: {combined_file}")
        
        # Compute disproportionity metrics
        logger.info("Computing disproportionity metrics...")
        metrics_df = compute_disproportionity_metrics(all_predictions)
        
        # Save metrics
        metrics_file = output_dir / "disproportionity_metrics.csv"
        metrics_df.to_csv(metrics_file, index=False)
        logger.info(f"Saved metrics to: {metrics_file}")
        
        # Create visualizations
        logger.info("Generating visualizations...")
        
        # Heatmap
        heatmap_file = viz_dir / "drug_hormone_heatmap.png"
        create_heatmap(all_predictions, heatmap_file)
        logger.info(f"Created heatmap: {heatmap_file}")
        
        # Bar chart
        bar_chart_file = viz_dir / "disproportionity_bar_chart.png"
        create_disproportionity_bar_chart(metrics_df, bar_chart_file)
        logger.info(f"Created bar chart: {bar_chart_file}")
        
        # Scatter plot
        scatter_file = viz_dir / "male_vs_female_scatter.png"
        create_scatter_plot(metrics_df, scatter_file)
        logger.info(f"Created scatter plot: {scatter_file}")
        
        # Create summary report
        logger.info("Creating summary report...")
        report_file = output_dir / "sex_dependent_summary.json"
        report = create_summary_report(all_predictions, metrics_df, report_file)
        logger.info(f"Saved summary report to: {report_file}")
        
        # Print summary
        print("\n" + "=" * 70)
        print("SEX-DEPENDENT ANALYSIS SUMMARY")
        print("=" * 70)
        print(f"\nTotal Drugs: {len(metrics_df)}")
        print(f"Mean Disproportionity: {report['overall_statistics']['mean_disproportionity']:.4f}")
        print(f"Max Disproportionity: {report['overall_statistics']['max_disproportionity']:.4f}")
        print("\nTop 5 Drugs by Disproportionity:")
        for i, drug_info in enumerate(report['top_disproportionity_drugs'], 1):
            print(f"  {i}. {drug_info['Drug']}: {drug_info['Disproportionity_Score']:.4f}")
        print("\n" + "=" * 70)
        print(f"\nResults saved to: {output_dir}")
        print("=" * 70)
        
        logger.info("Phase 3 completed successfully!")
        
    except Exception as e:
        logger.error(f"Error in Phase 3: {e}", exc_info=True)
        raise

if __name__ == "__main__":
    main()








