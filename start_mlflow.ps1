# PowerShell script to start MLflow UI on Windows
# Fixes WinError 10022 by using 127.0.0.1

Write-Host "Starting MLflow UI (Windows Compatible)..." -ForegroundColor Green
Write-Host "URL: http://localhost:5000" -ForegroundColor Cyan
Write-Host "Press CTRL+C to stop" -ForegroundColor Yellow
Write-Host ""

# Use 127.0.0.1 instead of 0.0.0.0 for Windows compatibility
# Use single worker to avoid multiprocessing issues
python -m mlflow ui `
    --host 127.0.0.1 `
    --port 5000 `
    --backend-store-uri file:./mlruns `
    --workers 1


