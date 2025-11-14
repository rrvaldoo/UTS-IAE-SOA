# PowerShell script to setup virtual environment for all services
Write-Host "Setting up Virtual Environment for Food Delivery System..." -ForegroundColor Green

# Check if Python is installed
try {
    $pythonVersion = python --version
    Write-Host "Found: $pythonVersion" -ForegroundColor Cyan
} catch {
    Write-Host "Error: Python is not installed or not in PATH" -ForegroundColor Red
    exit 1
}

# Create main virtual environment
Write-Host "`nCreating main virtual environment..." -ForegroundColor Yellow
if (Test-Path "venv") {
    Write-Host "Virtual environment already exists. Skipping..." -ForegroundColor Yellow
} else {
    python -m venv venv
    Write-Host "Virtual environment created successfully!" -ForegroundColor Green
}

# Activate virtual environment
Write-Host "`nActivating virtual environment..." -ForegroundColor Yellow
& "venv\Scripts\Activate.ps1"

# Upgrade pip
Write-Host "`nUpgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip

# Install dependencies for all services
Write-Host "`nInstalling dependencies..." -ForegroundColor Yellow

Write-Host "`n[1/6] Installing User Service dependencies..." -ForegroundColor Cyan
pip install -r user-service/requirements.txt

Write-Host "`n[2/6] Installing Restaurant Service dependencies..." -ForegroundColor Cyan
pip install -r restaurant-service/requirements.txt

Write-Host "`n[3/6] Installing Order Service dependencies..." -ForegroundColor Cyan
pip install -r order-service/requirements.txt

Write-Host "`n[4/6] Installing Payment Service dependencies..." -ForegroundColor Cyan
pip install -r payment-service/requirements.txt

Write-Host "`n[5/6] Installing Delivery Service dependencies..." -ForegroundColor Cyan
pip install -r delivery-service/requirements.txt

Write-Host "`n[6/6] Installing API Gateway dependencies..." -ForegroundColor Cyan
pip install -r api-gateway/requirements.txt

Write-Host "`n" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host "Setup completed successfully!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host "`nTo activate virtual environment, run:" -ForegroundColor Yellow
Write-Host "  .\venv\Scripts\Activate.ps1" -ForegroundColor Cyan
Write-Host "`nOr use the start script:" -ForegroundColor Yellow
Write-Host "  .\scripts\start-all.ps1" -ForegroundColor Cyan
Write-Host "`n"

