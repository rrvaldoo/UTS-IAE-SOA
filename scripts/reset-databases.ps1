# PowerShell script to reset all databases
Write-Host "Resetting all databases..." -ForegroundColor Yellow
Write-Host "This will delete all existing data!" -ForegroundColor Red

$confirm = Read-Host "Are you sure? (yes/no)"
if ($confirm -ne "yes") {
    Write-Host "Cancelled." -ForegroundColor Yellow
    exit
}

# List of database files
$databases = @(
    "user-service\user_service.db",
    "restaurant-service\restaurant_service.db",
    "order-service\order_service.db",
    "payment-service\payment_service.db",
    "delivery-service\delivery_service.db"
)

foreach ($db in $databases) {
    if (Test-Path $db) {
        Remove-Item $db -Force
        Write-Host "Deleted: $db" -ForegroundColor Green
    } else {
        Write-Host "Not found: $db" -ForegroundColor Yellow
    }
}

Write-Host "`nAll databases reset. Restart services to recreate with sample data." -ForegroundColor Green

