# MLflow Windows Fix - WinError 10022 Solution

## ✅ Problem Fixed!

The error `OSError: [WinError 10022] An invalid argument was supplied` occurs because:

1. **Windows doesn't support `0.0.0.0`** as a host binding
2. **Multiprocessing issues** with uvicorn on Windows

## 🔧 Solution

### Fixed Configuration:
- **Host**: Changed from `0.0.0.0` → `127.0.0.1` (Windows compatible)
- **Workers**: Changed to single worker mode (`--workers 1`)
- **Port**: Still 5000

## 🚀 How to Start MLflow UI (Windows)

### Option 1: Using Python Script (Recommended)
```bash
python start_mlflow_ui_windows.py
```

### Option 2: Using PowerShell Script
```powershell
.\start_mlflow.ps1
```

### Option 3: Direct Command
```bash
python -m mlflow ui --host 127.0.0.1 --port 5000 --workers 1
```

### Option 4: Single Command (Alternative Port)
```bash
python -m mlflow ui --host 127.0.0.1 --port 5001 --workers 1
```

## ✅ Verify It's Working

```bash
python check_mlflow_ui.py
```

Or open browser: **http://localhost:5000**

## 📝 What Changed

### Before (Causing Error):
```bash
mlflow ui --host 0.0.0.0 --port 5000
```
❌ Causes `WinError 10022` on Windows

### After (Fixed):
```bash
mlflow ui --host 127.0.0.1 --port 5000 --workers 1
```
✅ Works on Windows!

## 🔍 Troubleshooting

### If port 5000 is busy:
```bash
# Use port 5001
python -m mlflow ui --host 127.0.0.1 --port 5001 --workers 1
```

### If still having issues:
1. Kill all Python processes:
   ```powershell
   Get-Process python | Stop-Process -Force
   ```

2. Wait 2 seconds, then start:
   ```bash
   python start_mlflow_ui_windows.py
   ```

### Check if it's running:
```bash
python check_mlflow_ui.py
```

## 🎯 Quick Start

**Just run:**
```bash
python start_mlflow_ui_windows.py
```

Then open: **http://localhost:5000**

That's it! No more Windows errors! 🎉


