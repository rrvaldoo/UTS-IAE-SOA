# Dokumentasi Komunikasi Antar Services

Dokumen ini menjelaskan bagaimana semua services saling terhubung dan berkomunikasi.

## 🔗 Architecture Overview

```
Frontend (Browser)
    ↓
API Gateway (Port 3000)
    ↓
┌─────────────────────────────────────────┐
│  User Service (3001)                   │
│  Restaurant Service (3002)             │
│  Order Service (3003)                  │
│  Payment Service (3004)                │
│  Delivery Service (3005)               │
└─────────────────────────────────────────┘
```

## 📡 Inter-Service Communication

### 1. User Service ↔ Delivery Service

**Flow: Driver mengambil pesanan**

```
Frontend → API Gateway → Delivery Service
                         ↓
                    User Service (internal/users/{id})
                         ↓
                    Create/Find Driver Record
                         ↓
                    Assign Delivery
```

**Endpoint:**
- Delivery Service calls: `GET http://localhost:3001/internal/users/{user_id}`
- Response: User data (id, username, full_name, phone, role)

**Use Case:**
- Driver mengambil pesanan → Delivery Service perlu data driver dari User Service
- Delivery Service membuat Driver record jika belum ada

### 2. Order Service ↔ Delivery Service

**Flow: Order membuat delivery dan update status**

```
Order Service (Create Order)
    ↓
POST /internal/deliveries/create
    ↓
Delivery Service (Create Delivery)
    ↓
Driver takes delivery
    ↓
Delivery Service notifies Order Service
    ↓
PUT /internal/orders/{order_id}/delivery-status
```

**Endpoints:**
- Order Service calls: `POST http://localhost:3005/internal/deliveries/create`
- Delivery Service calls: `PUT http://localhost:3003/internal/orders/{order_id}/delivery-status`

**Status Flow:**
- `pending` → Order dibuat, delivery belum diambil
- `assigned` → Driver mengambil delivery
- `picked_up` → Driver mengambil dari restoran
- `on_the_way` → Driver dalam perjalanan
- `delivered` → Delivery selesai

### 3. Order Service ↔ Payment Service

**Flow: Payment processing**

```
Order Service (Create Order)
    ↓
Payment Service (Process Payment)
    ↓
Update Order Status
```

### 4. Order Service ↔ User Service

**Flow: Validasi user saat membuat order**

```
Order Service (Create Order)
    ↓
POST /internal/users/validate
    ↓
User Service (Validate User)
```

## 🔧 Service Configuration

### User Service
```python
PORT = 3001
SERVICE_NAME = 'user-service'
JWT_SECRET = 'jwt-secret-key-change-in-production'
```

### Delivery Service
```python
PORT = 3005
SERVICE_NAME = 'delivery-service'
ORDER_SERVICE_URL = 'http://localhost:3003'
USER_SERVICE_URL = 'http://localhost:3001'
```

### Order Service
```python
PORT = 3003
SERVICE_NAME = 'order-service'
PAYMENT_SERVICE_URL = 'http://localhost:3004'
DELIVERY_SERVICE_URL = 'http://localhost:3005'
USER_SERVICE_URL = 'http://localhost:3001'
```

## 🔐 Authentication Flow

```
1. User login → User Service
2. User Service → Generate JWT Token
3. Frontend → Store token
4. Frontend → API Gateway (with Bearer token)
5. API Gateway → Verify token → Proxy to service
```

## 📝 Internal Endpoints

### User Service Internal Endpoints

- `GET /internal/users/{user_id}` - Get user by ID
- `POST /internal/users/validate` - Validate user

### Delivery Service Internal Endpoints

- `POST /internal/deliveries/create` - Create delivery from order
- `POST /internal/deliveries/assign-driver` - Assign driver automatically
- `GET /internal/deliveries/order/{order_id}` - Get delivery by order ID

### Order Service Internal Endpoints

- `PUT /internal/orders/{order_id}/delivery-status` - Update delivery status

## 🐛 Error Handling

### Common Issues

1. **Service Unavailable (503)**
   - Check if service is running
   - Check service URL in config

2. **Connection Timeout**
   - Check network connectivity
   - Verify service ports are open

3. **Authentication Failed (401)**
   - Token expired or invalid
   - User doesn't exist

4. **Driver Not Found (404)**
   - Driver record not created yet
   - User Service unavailable

## 🔍 Debugging Tips

1. **Check Service Health:**
   ```bash
   curl http://localhost:3000/health
   ```

2. **Check Individual Services:**
   ```bash
   curl http://localhost:3001/health  # User Service
   curl http://localhost:3005/health  # Delivery Service
   ```

3. **Test Internal Communication:**
   ```bash
   # Test User Service internal endpoint
   curl http://localhost:3001/internal/users/1
   
   # Test Delivery Service internal endpoint
   curl -X POST http://localhost:3005/internal/deliveries/create \
     -H "Content-Type: application/json" \
     -d '{"order_id": 1, "pickup_address": "test", "delivery_address": "test"}'
   ```

## ✅ Testing Communication

### Test 1: Driver mengambil pesanan

```bash
# 1. Login sebagai driver
curl -X POST http://localhost:3000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"driver","password":"driver123"}'

# 2. Lihat available deliveries (gunakan token dari step 1)
curl -X GET "http://localhost:3000/api/delivery-service/drivers/2/deliveries/available" \
  -H "Authorization: Bearer YOUR_TOKEN"

# 3. Take delivery (gunakan token dan delivery_id dari step 2)
curl -X POST "http://localhost:3000/api/delivery-service/drivers/2/deliveries/1/take" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Test 2: Check inter-service communication

```bash
# Delivery Service → User Service
curl http://localhost:3001/internal/users/2

# Should return user data for driver
```

## 🔄 Data Flow: Driver mengambil pesanan

1. **Frontend Request:**
   ```
   POST /api/delivery-service/drivers/{user_id}/deliveries/{delivery_id}/take
   Authorization: Bearer {token}
   ```

2. **API Gateway:**
   - Verifies JWT token
   - Extracts user_id from token
   - Validates driver role
   - Proxies to Delivery Service

3. **Delivery Service:**
   - Gets delivery from database
   - Validates delivery status (must be 'pending')
   - Calls User Service: `GET /internal/users/{user_id}`
   - Creates or finds Driver record
   - Assigns delivery to driver
   - Updates driver availability
   - Notifies Order Service: `PUT /internal/orders/{order_id}/delivery-status`

4. **Response:**
   ```json
   {
     "success": true,
     "message": "Delivery assigned successfully",
     "delivery": {
       "id": 1,
       "order_id": 5,
       "driver_id": 1,
       "status": "assigned",
       ...
     }
   }
   ```

## 📊 Service Dependencies

```
Delivery Service depends on:
  - User Service (get driver info)
  - Order Service (notify status updates)

Order Service depends on:
  - User Service (validate users)
  - Payment Service (process payments)
  - Delivery Service (create deliveries)

Payment Service depends on:
  - Order Service (get order details)

Restaurant Service:
  - Standalone (no dependencies)
```

## 🚀 Running All Services

Pastikan semua services berjalan:

1. **User Service:** `python user-service/app.py`
2. **Restaurant Service:** `python restaurant-service/app.py`
3. **Order Service:** `python order-service/app.py`
4. **Payment Service:** `python payment-service/app.py`
5. **Delivery Service:** `python delivery-service/app.py`
6. **API Gateway:** `python api-gateway/app.py`

Atau gunakan script:
```bash
# Windows
.\scripts\start-all.ps1

# Linux/Mac
./scripts/start-all.sh
```

---

**Catatan:** Semua internal endpoints tidak memerlukan authentication, hanya untuk komunikasi antar services.

