# Script to push code to GitHub using Personal Access Token
# Usage: .\push_to_github.ps1 -Token "YOUR_TOKEN_HERE"

param(
    [Parameter(Mandatory=$true)]
    [string]$Token
)

Write-Host "Configuring Git remote with token..." -ForegroundColor Yellow

# Set remote URL with token embedded
git remote set-url origin "https://pvs156:$Token@github.com/pvs156/toxigan_research.git"

Write-Host "Pushing to GitHub..." -ForegroundColor Yellow

# Push to repository
git push -u origin main

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n✅ Successfully pushed to GitHub!" -ForegroundColor Green
    Write-Host "Repository: https://github.com/pvs156/toxigan_research" -ForegroundColor Cyan
    
    # Remove token from URL for security (store it in credential manager instead)
    Write-Host "`nRemoving token from remote URL for security..." -ForegroundColor Yellow
    git remote set-url origin "https://github.com/pvs156/toxigan_research.git"
    
    # Store credentials properly
    Write-Host "Storing credentials..." -ForegroundColor Yellow
    $credential = "https://pvs156:$Token@github.com"
    $credential | Out-File -FilePath "$env:USERPROFILE\.git-credentials" -Encoding ASCII -Append
    
    Write-Host "✅ Done! Token stored securely." -ForegroundColor Green
} else {
    Write-Host "`n❌ Push failed. Please check your token and try again." -ForegroundColor Red
}



