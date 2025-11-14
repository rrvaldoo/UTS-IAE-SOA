# PowerShell script to start all services
param(
    [switch]$NoFrontend
)

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Food Delivery System - Start All Services" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Get root directory
$rootDir = Split-Path -Parent $PSScriptRoot

# Check if virtual environment exists and activate it
$venvPath = Join-Path $rootDir "venv"
if (Test-Path $venvPath) {
    Write-Host "[INFO] Using virtual environment..." -ForegroundColor Cyan
    $pythonCmd = Join-Path $venvPath "Scripts\python.exe"
} else {
    Write-Host "[WARN] Virtual environment not found. Using system Python..." -ForegroundColor Yellow
    $pythonCmd = "python"
    
    # Check if Python is available
    try {
        $null = & $pythonCmd --version
    } catch {
        Write-Host "[ERROR] Python not found! Please install Python or create virtual environment." -ForegroundColor Red
        exit 1
    }
}

Write-Host "[INFO] Python command: $pythonCmd" -ForegroundColor Gray
Write-Host ""

# Store process IDs for cleanup
$processes = @()

# Function to start a service
function Start-Service {
    param(
        [string]$ServiceName,
        [string]$ServicePath,
        [int]$Port,
        [string]$Description
    )
    
    Write-Host "[STARTING] $ServiceName on port $Port..." -ForegroundColor Yellow
    Write-Host "  Path: $ServicePath" -ForegroundColor Gray
    Write-Host "  $Description" -ForegroundColor Gray
    
    $fullPath = Join-Path $rootDir $ServicePath
    $windowTitle = "Food Delivery - $ServiceName (Port $Port)"
    
    $process = Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$fullPath'; Write-Host '========================================' -ForegroundColor Cyan; Write-Host '$windowTitle' -ForegroundColor Green; Write-Host '========================================' -ForegroundColor Cyan; Write-Host ''; $pythonCmd app.py" -PassThru
    
    $processes += @{
        Name = $ServiceName
        Process = $process
        Port = $Port
    }
    
    Start-Sleep -Seconds 2
    Write-Host "[OK] $ServiceName started (PID: $($process.Id))`n" -ForegroundColor Green
}

# Start all services
Write-Host "Starting Services..." -ForegroundColor Cyan
Write-Host "----------------------------------------`n" -ForegroundColor Gray

# Start API Gateway
Start-Service -ServiceName "API Gateway" -ServicePath "api-gateway" -Port 3000 -Description "Main API Gateway for all services"

# Start User Service
Start-Service -ServiceName "User Service" -ServicePath "user-service" -Port 3001 -Description "User management and authentication"

# Start Restaurant Service
Start-Service -ServiceName "Restaurant Service" -ServicePath "restaurant-service" -Port 3002 -Description "Restaurant and menu management"

# Start Order Service
Start-Service -ServiceName "Order Service" -ServicePath "order-service" -Port 3003 -Description "Order management"

# Start Payment Service
Start-Service -ServiceName "Payment Service" -ServicePath "payment-service" -Port 3004 -Description "Payment processing"

# Start Delivery Service
Start-Service -ServiceName "Delivery Service" -ServicePath "delivery-service" -Port 3005 -Description "Delivery and driver management"

# Wait a bit more for all services to initialize
Write-Host "Waiting for services to initialize..." -ForegroundColor Yellow
Start-Sleep -Seconds 3

# Start Frontend if not disabled
if (-not $NoFrontend) {
    Write-Host ""
    Write-Host "[STARTING] Frontend Server on port 8000..." -ForegroundColor Yellow
    $frontendPath = Join-Path $rootDir "frontend"
    $frontendProcess = Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$frontendPath'; Write-Host '========================================' -ForegroundColor Cyan; Write-Host 'Food Delivery - Frontend Server (Port 8000)' -ForegroundColor Green; Write-Host '========================================' -ForegroundColor Cyan; Write-Host ''; $pythonCmd -m http.server 8000" -PassThru
    $processes += @{
        Name = "Frontend"
        Process = $frontendProcess
        Port = 8000
    }
    Start-Sleep -Seconds 2
    Write-Host "[OK] Frontend started (PID: $($frontendProcess.Id))`n" -ForegroundColor Green
}

# Summary
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  All Services Started Successfully!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Services Running:" -ForegroundColor Yellow
Write-Host "  - API Gateway:     http://localhost:3000" -ForegroundColor Cyan
Write-Host "  - User Service:    http://localhost:3001" -ForegroundColor Cyan
Write-Host "  - Restaurant:      http://localhost:3002" -ForegroundColor Cyan
Write-Host "  - Order Service:   http://localhost:3003" -ForegroundColor Cyan
Write-Host "  - Payment Service: http://localhost:3004" -ForegroundColor Cyan
Write-Host "  - Delivery Service: http://localhost:3005" -ForegroundColor Cyan
if (-not $NoFrontend) {
    Write-Host "  - Frontend:        http://localhost:8000" -ForegroundColor Cyan
}
Write-Host ""
Write-Host "API Documentation:" -ForegroundColor Yellow
Write-Host "  - Swagger Docs:    http://localhost:3001/api-docs (User Service)" -ForegroundColor Gray
Write-Host "                     http://localhost:3005/api-docs (Delivery Service)" -ForegroundColor Gray
Write-Host ""
Write-Host "Access Application:" -ForegroundColor Yellow
if (-not $NoFrontend) {
    Write-Host "  Open browser: http://localhost:8000" -ForegroundColor Green
} else {
    Write-Host "  Open frontend/index.html in browser" -ForegroundColor Green
}
Write-Host ""
Write-Host "Note: Each service runs in a separate PowerShell window." -ForegroundColor Gray
Write-Host "      Close the windows to stop individual services." -ForegroundColor Gray
Write-Host ""
Write-Host "Press any key to exit this script (services will keep running)..." -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

