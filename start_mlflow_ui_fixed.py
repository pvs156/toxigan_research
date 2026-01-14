#!/usr/bin/env python3
"""
Start MLflow UI - Fixed version to avoid PowerShell errors
"""

import subprocess
import sys
import os
from pathlib import Path

def start_mlflow_ui():
    """Start MLflow UI."""
    print("=" * 60)
    print("Starting MLflow UI (Fixed Version)")
    print("=" * 60)
    
    # Check if mlruns exists
    if not Path('mlruns').exists():
        print("Creating mlruns directory...")
        Path('mlruns').mkdir(exist_ok=True)
    
    print("\n✅ MLflow UI Starting...")
    print("   URL: http://localhost:5000")
    print("   Tracking URI: file:./mlruns")
    print("\n⚠ Press CTRL+C in this window to stop the server")
    print("   (This will run in the foreground)")
    print("-" * 60)
    print()
    
    # Start MLflow UI - redirect stderr to avoid PowerShell errors
    try:
        # Use localhost instead of 0.0.0.0 to avoid firewall issues
        subprocess.run([
            sys.executable, '-m', 'mlflow', 'ui',
            '--host', '127.0.0.1',  # Use localhost instead of 0.0.0.0
            '--port', '5000',
            '--backend-store-uri', 'file:./mlruns'
        ], check=True)
    except KeyboardInterrupt:
        print("\n\n✅ MLflow UI stopped successfully")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Error: {e}")
        print("\nTroubleshooting:")
        print("1. Check if port 5000 is in use:")
        print("   netstat -ano | findstr :5000")
        print("\n2. Try a different port:")
        print("   python -m mlflow ui --port 5001")
        print("\n3. Check if mlruns directory exists:")
        print("   dir mlruns")

if __name__ == '__main__':
    start_mlflow_ui()


