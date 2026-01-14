#!/usr/bin/env python3
"""
Start MLflow UI with proper handling
"""

import subprocess
import sys
import time
import webbrowser
from pathlib import Path

def start_mlflow_ui():
    """Start MLflow UI."""
    print("=" * 60)
    print("Starting MLflow UI...")
    print("=" * 60)
    
    # Check if mlruns exists
    if not Path('mlruns').exists():
        print("⚠ Warning: mlruns directory not found!")
        print("Creating mlruns directory...")
        Path('mlruns').mkdir(exist_ok=True)
    
    # Start MLflow UI
    print("\n🚀 Starting MLflow UI server...")
    print("   URL: http://localhost:5000")
    print("   (Press CTRL+C to stop)\n")
    
    try:
        # Start MLflow UI
        subprocess.run([
            sys.executable, '-m', 'mlflow', 'ui',
            '--host', '0.0.0.0',
            '--port', '5000'
        ], check=True)
    except KeyboardInterrupt:
        print("\n\n✓ MLflow UI stopped")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Error starting MLflow UI: {e}")
        print("\nTrying alternative method...")
        print("\nYou can manually start MLflow UI with:")
        print("  mlflow ui --host 0.0.0.0 --port 5000")
        print("\nOr try a different port:")
        print("  mlflow ui --host 0.0.0.0 --port 5001")

if __name__ == '__main__':
    start_mlflow_ui()


