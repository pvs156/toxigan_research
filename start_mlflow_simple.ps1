# Simple PowerShell script to start MLflow UI
# This avoids the PowerShell error message

$ErrorActionPreference = "SilentlyContinue"

Write-Host "Starting MLflow UI..."
Write-Host "URL: http://localhost:5000"
Write-Host ""
Write-Host "Press CTRL+C to stop"
Write-Host ""

# Start MLflow UI
python -m mlflow ui --host 127.0.0.1 --port 5000


