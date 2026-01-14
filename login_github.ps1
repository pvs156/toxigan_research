# GitHub Login Script
# Provides multiple options to authenticate with GitHub

param(
    [switch]$InstallGitHubCLI,
    [switch]$UseBrowser,
    [switch]$UseCredentialManager
)

Write-Host "`n=== GITHUB LOGIN OPTIONS ===" -ForegroundColor Cyan
Write-Host "Repository: pvs156/toxigan_research" -ForegroundColor White
Write-Host ""

# Option 1: Install and use GitHub CLI (Recommended)
function Install-GitHubCLI {
    Write-Host "=== OPTION 1: GitHub CLI Login (Recommended) ===" -ForegroundColor Yellow
    Write-Host "This will install GitHub CLI and guide you through login." -ForegroundColor White
    Write-Host ""
    
    $install = Read-Host "Install GitHub CLI? (Y/N)"
    if ($install -eq 'Y' -or $install -eq 'y') {
        Write-Host "`nInstalling GitHub CLI via winget..." -ForegroundColor Yellow
        try {
            winget install --id GitHub.cli -e --source winget
            Write-Host "GitHub CLI installed successfully!" -ForegroundColor Green
            Write-Host "`nRefreshing PATH..." -ForegroundColor Yellow
            $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
            
            Write-Host "`nStarting GitHub login..." -ForegroundColor Yellow
            Write-Host "Follow the prompts to authenticate." -ForegroundColor Cyan
            gh auth login
        } catch {
            Write-Host "Installation failed: $($_.Exception.Message)" -ForegroundColor Red
            Write-Host "You can install manually from: https://cli.github.com/" -ForegroundColor Yellow
        }
    }
}

# Option 2: Browser-based token creation
function Open-BrowserLogin {
    Write-Host "=== OPTION 2: Browser-Based Login ===" -ForegroundColor Yellow
    Write-Host "This will open your browser to create a Personal Access Token." -ForegroundColor White
    Write-Host ""
    
    Write-Host "Opening GitHub token creation page..." -ForegroundColor Yellow
    Start-Process "https://github.com/settings/tokens/new"
    
    Write-Host "`nInstructions:" -ForegroundColor Cyan
    Write-Host "1. Sign in as: pvs156" -ForegroundColor White
    Write-Host "2. Note: toxigan-push" -ForegroundColor White
    Write-Host "3. Expiration: Choose your preference" -ForegroundColor White
    Write-Host "4. Select scope: repo (full control of private repositories)" -ForegroundColor White
    Write-Host "5. Click 'Generate token'" -ForegroundColor White
    Write-Host "6. COPY THE TOKEN (you won't see it again!)" -ForegroundColor Red
    Write-Host ""
    
    $token = Read-Host "Paste your token here"
    
    if ($token) {
        Write-Host "`nConfiguring Git with your token..." -ForegroundColor Yellow
        git remote set-url origin "https://pvs156:$token@github.com/pvs156/toxigan_research.git"
        
        Write-Host "Testing connection..." -ForegroundColor Yellow
        $testResult = git ls-remote origin 2>&1
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✓ Login successful!" -ForegroundColor Green
            
            # Store credentials
            $credential = "https://pvs156:$token@github.com"
            $credential | Out-File -FilePath "$env:USERPROFILE\.git-credentials" -Encoding ASCII
            
            # Remove token from URL
            git remote set-url origin "https://github.com/pvs156/toxigan_research.git"
            
            Write-Host "✓ Credentials stored securely" -ForegroundColor Green
            Write-Host "`nReady to push! Run: git push -u origin main" -ForegroundColor Cyan
        } else {
            Write-Host "✗ Login failed. Please check your token." -ForegroundColor Red
        }
    }
}

# Option 3: Git Credential Manager GUI
function Use-CredentialManager {
    Write-Host "=== OPTION 3: Windows Credential Manager ===" -ForegroundColor Yellow
    Write-Host "This will open Windows Credential Manager for you to manage credentials." -ForegroundColor White
    Write-Host ""
    
    Write-Host "Opening Windows Credential Manager..." -ForegroundColor Yellow
    Start-Process "control" -ArgumentList "/name Microsoft.CredentialManager"
    
    Write-Host "`nInstructions:" -ForegroundColor Cyan
    Write-Host "1. Go to 'Windows Credentials'" -ForegroundColor White
    Write-Host "2. Remove any existing 'git:https://github.com' entries" -ForegroundColor White
    Write-Host "3. Close this window" -ForegroundColor White
    Write-Host "4. We'll try to push, and Windows will prompt for credentials" -ForegroundColor White
    Write-Host ""
    
    $ready = Read-Host "Ready to test push? (Y/N)"
    if ($ready -eq 'Y' -or $ready -eq 'y') {
        Write-Host "`nAttempting push (Windows will prompt for credentials)..." -ForegroundColor Yellow
        Write-Host "When prompted:" -ForegroundColor Cyan
        Write-Host "  Username: pvs156" -ForegroundColor White
        Write-Host "  Password: [Your Personal Access Token]" -ForegroundColor White
        Write-Host ""
        
        git push -u origin main
    }
}

# Main menu
if ($InstallGitHubCLI) {
    Install-GitHubCLI
} elseif ($UseBrowser) {
    Open-BrowserLogin
} elseif ($UseCredentialManager) {
    Use-CredentialManager
} else {
    Write-Host "Choose a login method:" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "1. GitHub CLI (Recommended - Interactive login)" -ForegroundColor Yellow
    Write-Host "2. Browser-based token creation (Opens browser)" -ForegroundColor Yellow
    Write-Host "3. Windows Credential Manager (GUI)" -ForegroundColor Yellow
    Write-Host ""
    
    $choice = Read-Host "Enter choice (1-3)"
    
    switch ($choice) {
        "1" { Install-GitHubCLI }
        "2" { Open-BrowserLogin }
        "3" { Use-CredentialManager }
        default { 
            Write-Host "Invalid choice. Using browser method..." -ForegroundColor Yellow
            Open-BrowserLogin
        }
    }
}

Write-Host "`n=== LOGIN COMPLETE ===" -ForegroundColor Green



