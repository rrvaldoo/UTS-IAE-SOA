# PowerShell script to start frontend server
Write-Host "Starting Frontend Server..." -ForegroundColor Green

# Check if virtual environment exists
$venvPath = Join-Path $PSScriptRoot "..\venv"
if (Test-Path $venvPath) {
    Write-Host "Using virtual environment..." -ForegroundColor Cyan
    $pythonCmd = Join-Path $venvPath "Scripts\python.exe"
} else {
    Write-Host "Using system Python..." -ForegroundColor Yellow
    $pythonCmd = "python"
}

# Change to frontend directory
$frontendPath = Join-Path $PSScriptRoot "..\frontend"
Set-Location $frontendPath

Write-Host "`nFrontend server starting on http://localhost:8000" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop the server`n" -ForegroundColor Yellow

# Start HTTP server
& $pythonCmd -m http.server 8000

