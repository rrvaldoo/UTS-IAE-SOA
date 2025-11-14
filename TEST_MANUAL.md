# Panduan Test Manual - Token dan API

Panduan lengkap untuk test manual menggunakan PowerShell (Windows).

## 🚀 Quick Start - Copy Paste Command

### Test 1: Login dan Dapatkan Token

Buka PowerShell dan copy paste command berikut:

```powershell
# Login sebagai driver
$loginResponse = Invoke-RestMethod -Uri "http://localhost:3000/api/auth/login" -Method POST -ContentType "application/json" -Body '{"username":"driver","password":"driver123"}'

# Tampilkan hasil login
Write-Host "=== LOGIN RESULT ===" -ForegroundColor Green
$loginResponse | ConvertTo-Json -Depth 5

# Simpan token dan user info
$token = $loginResponse.token
$user = $loginResponse.user
$userId = $user.id

Write-Host "`nToken: $token" -ForegroundColor Cyan
Write-Host "User ID: $userId" -ForegroundColor Yellow
Write-Host "Role: $user.role" -ForegroundColor Yellow
```

### Test 2: Decode Token (Lihat Isi Token)

```powershell
# Decode token payload (tanpa verifikasi signature)
$tokenParts = $token.Split('.')
$payloadBase64 = $tokenParts[1]

# Fix padding jika perlu (Base64 di JWT mungkin tidak punya padding)
$mod = $payloadBase64.Length % 4
if ($mod -gt 0) {
    $payloadBase64 += "=" * (4 - $mod)
}

# Decode Base64 ke JSON
$payloadBytes = [System.Convert]::FromBase64String($payloadBase64)
$payloadJson = [System.Text.Encoding]::UTF8.GetString($payloadBytes)
$tokenPayload = $payloadJson | ConvertFrom-Json

Write-Host "`n=== TOKEN PAYLOAD ===" -ForegroundColor Green
Write-Host "User ID: $($tokenPayload.user_id)" -ForegroundColor Cyan
Write-Host "Username: $($tokenPayload.username)" -ForegroundColor Cyan
Write-Host "Role: $($tokenPayload.role)" -ForegroundColor Cyan
Write-Host "`nFull Payload:" -ForegroundColor Yellow
$tokenPayload | ConvertTo-Json -Depth 5
```

### ⚠️ TIPS: Cara Melihat Response Body (Termasuk Error)

**Gunakan `Invoke-WebRequest` (bukan `Invoke-RestMethod`) untuk melihat response body lengkap pada error:**

```powershell
# Test dengan error handling lengkap
$deliveryId = 5  # Ganti dengan delivery ID yang benar
$headers = @{"Authorization" = "Bearer $token"; "Content-Type" = "application/json"}

try {
    # Gunakan Invoke-WebRequest untuk dapat response detail
    $response = Invoke-WebRequest -Uri "http://localhost:3000/api/delivery-service/drivers/$userId/deliveries/$deliveryId/take" -Method POST -Headers $headers -ContentType "application/json"
    
    Write-Host "`n✓ SUCCESS!" -ForegroundColor Green
    Write-Host "Status Code: $($response.StatusCode)" -ForegroundColor Cyan
    
    # Parse JSON response
    $responseBody = $response.Content | ConvertFrom-Json
    Write-Host "`nResponse Body:" -ForegroundColor Yellow
    $responseBody | ConvertTo-Json -Depth 10
    
} catch {
    Write-Host "`n✗ ERROR!" -ForegroundColor Red
    
    # Get status code
    if ($_.Exception.Response) {
        $statusCode = [int]$_.Exception.Response.StatusCode
        Write-Host "Status Code: $statusCode" -ForegroundColor Yellow
        
        # Get response body dari error stream
        $errorStream = $_.Exception.Response.GetResponseStream()
        $reader = New-Object System.IO.StreamReader($errorStream)
        $responseBody = $reader.ReadToEnd()
        $reader.Close()
        $errorStream.Close()
        
        Write-Host "`n=== RESPONSE BODY (RAW) ===" -ForegroundColor Green
        Write-Host $responseBody -ForegroundColor Gray
        
        # Try to parse as JSON
        try {
            $errorData = $responseBody | ConvertFrom-Json
            Write-Host "`n=== RESPONSE BODY (PARSED) ===" -ForegroundColor Green
            Write-Host "Error: $($errorData.error)" -ForegroundColor Red
            if ($errorData.detail) {
                Write-Host "Detail: $($errorData.detail)" -ForegroundColor Yellow
            }
            $errorData | ConvertTo-Json -Depth 5
        } catch {
            Write-Host "`n(Response is not JSON, raw text above)" -ForegroundColor Yellow
        }
    } else {
        Write-Host "Error Message: $($_.Exception.Message)" -ForegroundColor Red
    }
}
```

**Perbedaan `Invoke-RestMethod` vs `Invoke-WebRequest`:**
- `Invoke-RestMethod`: Otomatis parse JSON, tapi error response body sulit dibaca
- `Invoke-WebRequest`: Manual parsing, tapi bisa lihat response body lengkap termasuk error

**Untuk debugging, gunakan `Invoke-WebRequest` agar bisa melihat response body dengan jelas!**
```

### Test 3: Test Health Check (Verifikasi Services)

```powershell
Write-Host "`n=== HEALTH CHECK ===" -ForegroundColor Green

# API Gateway
try {
    $gateway = Invoke-RestMethod -Uri "http://localhost:3000/health"
    Write-Host "API Gateway: OK" -ForegroundColor Green
} catch {
    Write-Host "API Gateway: FAILED - $($_.Exception.Message)" -ForegroundColor Red
}

# User Service
try {
    $userService = Invoke-RestMethod -Uri "http://localhost:3001/health"
    Write-Host "User Service: OK" -ForegroundColor Green
} catch {
    Write-Host "User Service: FAILED - $($_.Exception.Message)" -ForegroundColor Red
}

# Delivery Service
try {
    $deliveryService = Invoke-RestMethod -Uri "http://localhost:3005/health"
    Write-Host "Delivery Service: OK" -ForegroundColor Green
} catch {
    Write-Host "Delivery Service: FAILED - $($_.Exception.Message)" -ForegroundColor Red
}
```

### Test 4: Get Available Deliveries

```powershell
Write-Host "`n=== GET AVAILABLE DELIVERIES ===" -ForegroundColor Green

# Prepare headers
$headers = @{
    "Authorization" = "Bearer $token"
    "Content-Type" = "application/json"
}

try {
    $available = Invoke-RestMethod -Uri "http://localhost:3000/api/delivery-service/drivers/$userId/deliveries/available" -Method GET -Headers $headers
    
    Write-Host "Found $($available.Count) available deliveries" -ForegroundColor Yellow
    $available | ConvertTo-Json -Depth 5
    
    # Simpan delivery ID pertama jika ada
    if ($available.Count -gt 0) {
        $deliveryId = $available[0].id
        Write-Host "`nFirst Delivery ID: $deliveryId" -ForegroundColor Cyan
        $global:deliveryId = $deliveryId  # Simpan ke global variable
    } else {
        Write-Host "`nNo available deliveries" -ForegroundColor Yellow
    }
} catch {
    Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
    
    # Try to get error details
    if ($_.Exception.Response) {
        $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
        $responseBody = $reader.ReadToEnd()
        Write-Host "Response: $responseBody" -ForegroundColor Gray
    }
}
```

### Test 5: Take Delivery

```powershell
Write-Host "`n=== TAKE DELIVERY ===" -ForegroundColor Green

# Gunakan delivery ID dari test sebelumnya, atau set manual
if (-not $deliveryId) {
    Write-Host "Please run Test 4 first to get available delivery ID" -ForegroundColor Yellow
    Write-Host "Or set manually: `$deliveryId = 5" -ForegroundColor Yellow
    $deliveryId = Read-Host "Enter delivery ID to take"
}

Write-Host "Taking delivery ID: $deliveryId" -ForegroundColor Yellow
Write-Host "Driver ID: $userId" -ForegroundColor Yellow

try {
    $result = Invoke-RestMethod -Uri "http://localhost:3000/api/delivery-service/drivers/$userId/deliveries/$deliveryId/take" -Method POST -Headers $headers -ContentType "application/json"
    
    Write-Host "SUCCESS!" -ForegroundColor Green
    $result | ConvertTo-Json -Depth 5
    
} catch {
    Write-Host "ERROR!" -ForegroundColor Red
    Write-Host "Status: $($_.Exception.Response.StatusCode.value__)" -ForegroundColor Yellow
    Write-Host "Message: $($_.Exception.Message)" -ForegroundColor Yellow
    
    # Get error details
    if ($_.Exception.Response) {
        $stream = $_.Exception.Response.GetResponseStream()
        $reader = New-Object System.IO.StreamReader($stream)
        $responseBody = $reader.ReadToEnd()
        $reader.Close()
        $stream.Close()
        
        Write-Host "`nResponse Body:" -ForegroundColor Gray
        Write-Host $responseBody -ForegroundColor Gray
        
        # Try to parse as JSON
        try {
            $errorData = $responseBody | ConvertFrom-Json
            Write-Host "`nError: $($errorData.error)" -ForegroundColor Red
            if ($errorData.detail) {
                Write-Host "Detail: $($errorData.detail)" -ForegroundColor Yellow
            }
        } catch {
            Write-Host "Could not parse error response as JSON" -ForegroundColor Yellow
        }
    }
}
```

### Test 6: Get My Deliveries

```powershell
Write-Host "`n=== GET MY DELIVERIES ===" -ForegroundColor Green

try {
    $myDeliveries = Invoke-RestMethod -Uri "http://localhost:3000/api/delivery-service/drivers/$userId/deliveries" -Method GET -Headers $headers
    
    Write-Host "Found $($myDeliveries.Count) deliveries" -ForegroundColor Yellow
    $myDeliveries | ConvertTo-Json -Depth 5
    
} catch {
    Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
}
```

---

## 📝 ONE-LINER - Full Test Script

Copy paste semua command berikut sekaligus:

```powershell
# ===== FULL TEST SCRIPT =====
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  API TESTING - DRIVER TOKEN & DELIVERY" -ForegroundColor Green
Write-Host "========================================`n" -ForegroundColor Cyan

# 1. Login
Write-Host "[1] Logging in..." -ForegroundColor Yellow
$loginResponse = Invoke-RestMethod -Uri "http://localhost:3000/api/auth/login" -Method POST -ContentType "application/json" -Body '{"username":"driver","password":"driver123"}'
$token = $loginResponse.token
$user = $loginResponse.user
$userId = $user.id

Write-Host "✓ Login successful" -ForegroundColor Green
Write-Host "  User ID: $userId" -ForegroundColor Cyan
Write-Host "  Role: $($user.role)" -ForegroundColor Cyan

# 2. Decode Token
Write-Host "`n[2] Decoding token..." -ForegroundColor Yellow
$payloadBase64 = $token.Split('.')[1]
$mod = $payloadBase64.Length % 4
if ($mod -gt 0) { $payloadBase64 += "=" * (4 - $mod) }
$payloadJson = [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($payloadBase64))
$tokenPayload = $payloadJson | ConvertFrom-Json

Write-Host "✓ Token decoded" -ForegroundColor Green
Write-Host "  User ID in token: $($tokenPayload.user_id)" -ForegroundColor Cyan
Write-Host "  Role in token: $($tokenPayload.role)" -ForegroundColor Cyan
Write-Host "  Match: $($tokenPayload.user_id -eq $userId)" -ForegroundColor $(if($tokenPayload.user_id -eq $userId){'Green'}else{'Red'})

# 3. Get Available Deliveries
Write-Host "`n[3] Getting available deliveries..." -ForegroundColor Yellow
$headers = @{"Authorization" = "Bearer $token"; "Content-Type" = "application/json"}
try {
    $available = Invoke-RestMethod -Uri "http://localhost:3000/api/delivery-service/drivers/$userId/deliveries/available" -Method GET -Headers $headers
    Write-Host "✓ Found $($available.Count) available deliveries" -ForegroundColor Green
    if ($available.Count -gt 0) {
        $deliveryId = $available[0].id
        Write-Host "  First Delivery ID: $deliveryId" -ForegroundColor Cyan
        $available | Select-Object -First 1 | ConvertTo-Json
    }
} catch {
    Write-Host "✗ Error: $($_.Exception.Message)" -ForegroundColor Red
    $deliveryId = $null
}

# 4. Take Delivery (if available)
if ($deliveryId) {
    Write-Host "`n[4] Taking delivery $deliveryId..." -ForegroundColor Yellow
    try {
        $result = Invoke-RestMethod -Uri "http://localhost:3000/api/delivery-service/drivers/$userId/deliveries/$deliveryId/take" -Method POST -Headers $headers
        Write-Host "✓ SUCCESS!" -ForegroundColor Green
        $result | ConvertTo-Json
    } catch {
        Write-Host "✗ ERROR!" -ForegroundColor Red
        Write-Host "  Status: $($_.Exception.Response.StatusCode.value__)" -ForegroundColor Yellow
        if ($_.Exception.Response) {
            $stream = $_.Exception.Response.GetResponseStream()
            $reader = New-Object System.IO.StreamReader($stream)
            $responseBody = $reader.ReadToEnd()
            $reader.Close()
            $stream.Close()
            Write-Host "  Response: $responseBody" -ForegroundColor Gray
        }
    }
} else {
    Write-Host "`n[4] Skipping take delivery - no available deliveries" -ForegroundColor Yellow
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  TEST COMPLETED" -ForegroundColor Green
Write-Host "========================================`n" -ForegroundColor Cyan
```

---

## 🔍 Debug Specific Issues

### Check Token Format

```powershell
# Check token structure
$tokenParts = $token.Split('.')
Write-Host "Token parts count: $($tokenParts.Count)" -ForegroundColor Yellow
Write-Host "Should be 3 parts: header.payload.signature" -ForegroundColor Gray

if ($tokenParts.Count -ne 3) {
    Write-Host "ERROR: Invalid token format!" -ForegroundColor Red
} else {
    Write-Host "✓ Token format OK" -ForegroundColor Green
}
```

### Check User Service Connection

```powershell
# Test internal user endpoint (seperti yang digunakan delivery service)
$internalResponse = Invoke-RestMethod -Uri "http://localhost:3001/internal/users/$userId"
Write-Host "User Service Internal Endpoint:" -ForegroundColor Green
$internalResponse | ConvertTo-Json
```

### Test Endpoint Langsung ke Delivery Service (Skip Gateway)

```powershell
# Test langsung ke delivery service (bypass gateway)
Write-Host "Testing directly to Delivery Service..." -ForegroundColor Yellow

$directHeaders = @{"Authorization" = "Bearer $token"}
$directUrl = "http://localhost:3005/drivers/$userId/deliveries/$deliveryId/take"

try {
    $directResult = Invoke-RestMethod -Uri $directUrl -Method POST -Headers $directHeaders
    Write-Host "✓ Direct call SUCCESS" -ForegroundColor Green
    $directResult | ConvertTo-Json
} catch {
    Write-Host "✗ Direct call FAILED" -ForegroundColor Red
    Write-Host "  Error: $($_.Exception.Message)" -ForegroundColor Yellow
}
```

---

## 💡 Tips Troubleshooting

1. **Pastikan semua services berjalan:**
   ```powershell
   # Check ports
   netstat -ano | findstr :3000
   netstat -ano | findstr :3001
   netstat -ano | findstr :3005
   ```

2. **Clear token jika ada masalah:**
   ```powershell
   # Login ulang untuk dapat token baru
   $loginResponse = Invoke-RestMethod -Uri "http://localhost:3000/api/auth/login" -Method POST -ContentType "application/json" -Body '{"username":"driver","password":"driver123"}'
   $token = $loginResponse.token
   ```

3. **Test endpoint satu per satu** untuk melihat mana yang error

4. **Cek server console** untuk melihat logs detail

---

## 📋 Expected Output

Jika semua berjalan dengan baik, Anda akan melihat:

```
========================================
  API TESTING - DRIVER TOKEN & DELIVERY
========================================

[1] Logging in...
✓ Login successful
  User ID: 2
  Role: driver

[2] Decoding token...
✓ Token decoded
  User ID in token: 2
  Role in token: driver
  Match: True

[3] Getting available deliveries...
✓ Found 1 available deliveries
  First Delivery ID: 5

[4] Taking delivery 5...
✓ SUCCESS!
{
  "success": true,
  "message": "Delivery assigned successfully",
  "delivery": {
    ...
  }
}
```

---

**Catatan:** 
- Ganti `$deliveryId` dengan ID delivery yang benar jika tidak ada di available deliveries
- Semua command di atas menggunakan PowerShell native commands, tidak perlu cURL

