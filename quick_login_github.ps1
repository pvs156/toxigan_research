# Quick GitHub Login - Opens browser and guides you
Write-Host "`n=== QUICK GITHUB LOGIN ===" -ForegroundColor Cyan
Write-Host "Opening GitHub token creation page..." -ForegroundColor Yellow

# Open browser to token creation
Start-Process "https://github.com/settings/tokens/new"

Write-Host "`n=== FOLLOW THESE STEPS ===" -ForegroundColor Green
Write-Host ""
Write-Host "1. Sign in as: pvs156" -ForegroundColor White
Write-Host "2. Note: Enter 'toxigan-push'" -ForegroundColor White
Write-Host "3. Expiration: Choose (e.g., 90 days)" -ForegroundColor White
Write-Host "4. Select scope: ✓ repo (Full control of private repositories)" -ForegroundColor White
Write-Host "5. Click 'Generate token' at the bottom" -ForegroundColor White
Write-Host "6. IMPORTANT: COPY THE TOKEN NOW (you won't see it again!)" -ForegroundColor Red
Write-Host ""
Write-Host "After you copy the token, run this command:" -ForegroundColor Cyan
Write-Host "  .\setup_github_auth.ps1 -Token `"YOUR_TOKEN_HERE`"" -ForegroundColor Yellow
Write-Host ""
Write-Host "Or use the push script:" -ForegroundColor Cyan
Write-Host "  .\push_to_github.ps1 -Token `"YOUR_TOKEN_HERE`"" -ForegroundColor Yellow
Write-Host ""

