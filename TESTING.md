# Panduan Testing Food Delivery System

## Persiapan

Pastikan semua service sudah berjalan:
- ✅ API Gateway (Port 3000)
- ✅ User Service (Port 3001)
- ✅ Restaurant Service (Port 3002)
- ✅ Order Service (Port 3003)
- ✅ Payment Service (Port 3004)
- ✅ Delivery Service (Port 3005)

## Menjalankan Frontend

### Opsi 1: Menggunakan Script (Recommended)

**Windows (PowerShell):**
```powershell
.\scripts\start-frontend.ps1
```

**Linux/Mac:**
```bash
chmod +x scripts/start-frontend.sh
./scripts/start-frontend.sh
```

### Opsi 2: Manual

**Windows (PowerShell):**
```powershell
cd frontend
python -m http.server 8000
```

**Linux/Mac:**
```bash
cd frontend
python3 -m http.server 8000
```

### Opsi 3: Buka Langsung di Browser

Buka file `frontend/index.html` langsung di browser (mungkin ada CORS warning, tapi bisa diabaikan untuk testing).

## Akses Frontend

Setelah server berjalan, buka browser dan akses:
- **Frontend**: http://localhost:8000

## Testing Flow

### 1. Login/Register
- Buka http://localhost:8000
- Klik "Login" atau buka `login.html`
- **Default credentials:**
  - Username: `admin`
  - Password: `admin123`
- Atau register user baru

### 2. Browse Restaurants
- Setelah login, akan redirect ke home
- Lihat daftar restaurant yang tersedia
- Klik "View Menu" pada restaurant

### 3. View Menu & Add to Cart
- Lihat menu restaurant
- Klik "Add to Cart" untuk menambah item
- Cart akan muncul di bagian atas
- Klik "Checkout" untuk membuat order

### 4. Create Order
- Isi delivery address
- Order akan dibuat dan redirect ke "My Orders"

### 5. View Orders
- Lihat daftar order di "My Orders"
- Klik "Pay Now" untuk membayar order
- Klik "Track" untuk tracking order

### 6. Track Order
- Lihat detail order
- Lihat status delivery
- Lihat informasi driver (jika sudah assigned)

## Testing dengan Swagger

Setiap service memiliki Swagger UI untuk testing API:

- **User Service**: http://localhost:3001/api-docs
- **Restaurant Service**: http://localhost:3002/api-docs
- **Order Service**: http://localhost:3003/api-docs
- **Payment Service**: http://localhost:3004/api-docs
- **Delivery Service**: http://localhost:3005/api-docs

## Testing dengan Postman/cURL

### Login
```bash
curl -X POST http://localhost:3000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

### Get Restaurants
```bash
curl http://localhost:3000/api/restaurant-service/restaurants
```

### Create Order (dengan token)
```bash
curl -X POST http://localhost:3000/api/order-service/orders \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "user_id": 1,
    "restaurant_id": 1,
    "items": [{"menu_id": 1, "quantity": 2}],
    "delivery_address": "123 Main Street"
  }'
```

## Checklist Testing

### Frontend
- [ ] Login berhasil
- [ ] Register user baru berhasil
- [ ] Menampilkan daftar restaurant
- [ ] Menampilkan menu restaurant
- [ ] Add to cart berfungsi
- [ ] Checkout berhasil membuat order
- [ ] Menampilkan daftar orders
- [ ] Payment berhasil
- [ ] Tracking order berfungsi
- [ ] Logout berfungsi

### Backend API
- [ ] User Service - Login/Register
- [ ] User Service - Get Users
- [ ] Restaurant Service - Get Restaurants
- [ ] Restaurant Service - Get Menus
- [ ] Order Service - Create Order
- [ ] Order Service - Get Orders
- [ ] Payment Service - Process Payment
- [ ] Delivery Service - Get Deliveries
- [ ] API Gateway - Routing berfungsi
- [ ] API Gateway - Authentication berfungsi

## Troubleshooting

### CORS Error
Jika ada CORS error di browser console, pastikan:
- Semua service sudah berjalan
- API Gateway berjalan di port 3000
- Frontend mengakses API melalui API Gateway

### API Error
- Cek apakah semua service berjalan
- Cek health endpoint: http://localhost:3000/health
- Cek browser console untuk error detail
- Cek terminal setiap service untuk error log

### Frontend tidak load
- Pastikan HTTP server berjalan
- Cek apakah file CSS dan JS ter-load
- Buka browser console untuk melihat error

## Catatan

- Database akan dibuat otomatis saat pertama kali service dijalankan
- Sample data (restaurants, menus, drivers) akan dibuat otomatis
- Default user `admin/admin123` akan dibuat otomatis

