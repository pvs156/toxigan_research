#!/usr/bin/env python3
"""
Check if MLflow UI is accessible
"""

import requests
import subprocess
import sys
from pathlib import Path

def check_mlflow_ui():
    """Check if MLflow UI is running and accessible."""
    print("=" * 60)
    print("Checking MLflow UI Status...")
    print("=" * 60)
    
    url = "http://localhost:5000"
    
    try:
        response = requests.get(url, timeout=2)
        if response.status_code == 200:
            print(f"\n✅ MLflow UI is RUNNING!")
            print(f"   URL: {url}")
            print(f"   Status: {response.status_code}")
            print(f"\n📊 Access your experiments at:")
            print(f"   {url}")
            return True
        else:
            print(f"\n⚠ MLflow UI responded with status: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print(f"\n❌ MLflow UI is NOT running on {url}")
        print("\nTo start MLflow UI, run:")
        print("  python start_mlflow_ui.py")
        print("  OR")
        print("  mlflow ui --host 0.0.0.0 --port 5000")
        return False
    except Exception as e:
        print(f"\n❌ Error checking MLflow UI: {e}")
        return False

if __name__ == '__main__':
    try:
        import requests
    except ImportError:
        print("⚠ requests not installed. Installing...")
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'requests'])
        import requests
    
    check_mlflow_ui()


