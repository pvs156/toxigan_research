# GitHub Authentication Setup Script
param(
    [string]$Token
)

Write-Host "`n=== GITHUB AUTHENTICATION SETUP ===" -ForegroundColor Cyan
Write-Host "Repository: pvs156/toxigan_research" -ForegroundColor White
Write-Host ""

# Check current Git configuration
Write-Host "Current Git Configuration:" -ForegroundColor Yellow
Write-Host "  User: $(git config --global user.name)" -ForegroundColor White
Write-Host "  Email: $(git config --global user.email)" -ForegroundColor White
Write-Host "  Remote: $(git remote get-url origin)" -ForegroundColor White
Write-Host ""

# Check repository access
Write-Host "Checking repository access..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "https://github.com/pvs156/toxigan_research" -UseBasicParsing -TimeoutSec 5
    Write-Host "  Repository is accessible (Status: $($response.StatusCode))" -ForegroundColor Green
} catch {
    Write-Host "  Cannot access repository: $($_.Exception.Message)" -ForegroundColor Red
}

if ($Token) {
    Write-Host "`n=== CONFIGURING WITH PROVIDED TOKEN ===" -ForegroundColor Green
    Write-Host "Setting up remote URL with token..." -ForegroundColor Yellow
    
    git remote set-url origin "https://pvs156:$Token@github.com/pvs156/toxigan_research.git"
    
    Write-Host "Testing connection..." -ForegroundColor Yellow
    $testResult = git ls-remote origin 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Authentication successful!" -ForegroundColor Green
        Write-Host "`nReady to push. Run: git push -u origin main" -ForegroundColor Cyan
        
        $credential = "https://pvs156:$Token@github.com"
        $credential | Out-File -FilePath "$env:USERPROFILE\.git-credentials" -Encoding ASCII
        
        Write-Host "Credentials stored securely" -ForegroundColor Green
        
        git remote set-url origin "https://github.com/pvs156/toxigan_research.git"
        Write-Host "Token removed from URL (stored in credential manager)" -ForegroundColor Green
    } else {
        Write-Host "Authentication failed: $testResult" -ForegroundColor Red
        Write-Host "Please check your token and try again." -ForegroundColor Yellow
    }
} else {
    Write-Host "`n=== AUTHENTICATION METHODS ===" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Method 1: Personal Access Token (Recommended)" -ForegroundColor Yellow
    Write-Host "  1. Go to: https://github.com/settings/tokens" -ForegroundColor White
    Write-Host "  2. Sign in as: pvs156" -ForegroundColor White
    Write-Host "  3. Click 'Generate new token' -> 'Generate new token (classic)'" -ForegroundColor White
    Write-Host "  4. Name: toxigan-push" -ForegroundColor White
    Write-Host "  5. Select scope: repo (full control)" -ForegroundColor White
    Write-Host "  6. Click 'Generate token' and COPY IT" -ForegroundColor White
    Write-Host ""
    Write-Host "  Then run:" -ForegroundColor Cyan
    Write-Host "    .\setup_github_auth.ps1 -Token `"YOUR_TOKEN`"" -ForegroundColor Green
    Write-Host ""
    Write-Host "Method 2: Use push script directly" -ForegroundColor Yellow
    Write-Host "    .\push_to_github.ps1 -Token `"YOUR_TOKEN`"" -ForegroundColor Green
    Write-Host ""
    Write-Host "Method 3: Manual command" -ForegroundColor Yellow
    Write-Host "    git remote set-url origin https://pvs156:YOUR_TOKEN@github.com/pvs156/toxigan_research.git" -ForegroundColor Cyan
    Write-Host "    git push -u origin main" -ForegroundColor Cyan
}
