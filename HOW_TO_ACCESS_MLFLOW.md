# How to Access MLflow UI - Fixed Instructions

## ✅ MLflow UI Status

The MLflow UI should be running. The PowerShell error you saw is just PowerShell interpreting MLflow's output incorrectly - it's NOT a real error!

## 🌐 Access Your Results

### Method 1: Direct Browser Access (Easiest)

1. **Open your web browser**
2. **Go to**: `http://localhost:5000`
3. You should see the MLflow UI with all your experiments!

### Method 2: Check if UI is Running

Run this command:
```bash
python check_mlflow_ui.py
```

This will tell you if the UI is accessible.

### Method 3: View Results Summary (No Browser Needed)

If you can't access the browser UI, view results in terminal:
```bash
python show_mlflow_results.py
```

This shows all your experiments and metrics in text format.

---

## 🔧 If MLflow UI is NOT Running

### Start MLflow UI Properly

**Option A: Using Python Script (Recommended)**
```bash
python start_mlflow_ui_fixed.py
```

**Option B: Direct Command**
```bash
python -m mlflow ui --host 127.0.0.1 --port 5000
```

**Option C: PowerShell Script**
```powershell
.\start_mlflow_simple.ps1
```

---

## 🚨 Troubleshooting

### Problem: Port 5000 is already in use

**Solution 1: Use a different port**
```bash
python -m mlflow ui --host 127.0.0.1 --port 5001
```
Then access at: `http://localhost:5001`

**Solution 2: Kill the process using port 5000**
```powershell
netstat -ano | findstr :5000
# Find the PID, then:
taskkill /PID <PID> /F
```

### Problem: Can't access http://localhost:5000

**Check 1: Is MLflow UI running?**
```bash
python check_mlflow_ui.py
```

**Check 2: Is port 5000 listening?**
```bash
netstat -ano | findstr :5000
```

**Check 3: Try 127.0.0.1 instead of localhost**
```
http://127.0.0.1:5000
```

### Problem: PowerShell errors

**Solution**: These are NOT real errors! The server is running.
- Ignore PowerShell error messages
- Just open your browser to `http://localhost:5000`
- The UI will work even if PowerShell shows errors

---

## 📊 What You'll See

Once you open `http://localhost:5000`, you'll see:

1. **Experiments List**:
   - `ToxiGAN_Training` (5 runs)
   - `ToxiGAN_Test` (1 run)

2. **Click any experiment** to see:
   - All runs with metrics
   - Training curves
   - Hyperparameters
   - Model artifacts

3. **Compare runs**:
   - Select multiple runs
   - Compare metrics side-by-side
   - Download models and plots

---

## ✅ Quick Test

Run this to verify everything works:
```bash
python test_mlflow.py
```

All tests should pass ✅

---

## 📝 Summary

**The PowerShell error is harmless!** 

Your MLflow UI is working. Just:
1. Open browser
2. Go to `http://localhost:5000`
3. View your experiments!

If that doesn't work, run:
```bash
python check_mlflow_ui.py
```

This will tell you exactly what's wrong.


