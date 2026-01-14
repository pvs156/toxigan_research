#!/usr/bin/env python3
"""
Start MLflow UI - Windows Compatible Version
Fixes WinError 10022 by using 127.0.0.1 instead of 0.0.0.0
"""

import subprocess
import sys
from pathlib import Path

def start_mlflow_ui():
    """Start MLflow UI with Windows-compatible settings."""
    print("=" * 70)
    print("Starting MLflow UI (Windows Compatible)")
    print("=" * 70)
    
    # Check if mlruns exists
    if not Path('mlruns').exists():
        print("Creating mlruns directory...")
        Path('mlruns').mkdir(exist_ok=True)
    
    print("\n✅ Configuration:")
    print("   Host: 127.0.0.1 (Windows compatible)")
    print("   Port: 5000")
    print("   URL: http://localhost:5000")
    print("   Workers: 1 (single worker mode for Windows)")
    print("\n⚠ Press CTRL+C to stop the server")
    print("-" * 70)
    print()
    
    try:
        # Use 127.0.0.1 instead of 0.0.0.0 for Windows compatibility
        # Use --workers 1 to avoid multiprocessing issues on Windows
        subprocess.run([
            sys.executable, '-m', 'mlflow', 'ui',
            '--host', '127.0.0.1',  # Windows compatible
            '--port', '5000',
            '--backend-store-uri', 'file:./mlruns',
            '--workers', '1'  # Single worker for Windows
        ], check=True)
    except KeyboardInterrupt:
        print("\n\n✅ MLflow UI stopped successfully")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Error: {e}")
        print("\nTroubleshooting:")
        print("1. Try a different port:")
        print("   python -m mlflow ui --host 127.0.0.1 --port 5001")
        print("\n2. Check if port is in use:")
        print("   netstat -ano | findstr :5000")
        print("\n3. Verify mlruns directory:")
        print("   dir mlruns")

if __name__ == '__main__':
    start_mlflow_ui()


