# Panduan Driver - Login dan Mengambil Pesanan

Panduan lengkap untuk driver melakukan login dan mengambil pesanan dari user.

## 🔐 Cara Login sebagai Driver

### 1. Login melalui Frontend

**Langkah-langkah:**
1. Buka browser dan akses halaman login: `http://localhost:PORT/frontend/login.html`
2. Masukkan **Username** dan **Password** driver
3. Klik tombol **Login**

**Default Driver Account:**
- Username: `driver`
- Password: `driver123`
- Role: `driver`

Setelah login berhasil, sistem akan otomatis redirect ke **Driver Dashboard** (`driver.html`).

### 2. Login via API (untuk testing)

**Endpoint:**
```http
POST /api/auth/login
Content-Type: application/json

{
  "username": "driver",
  "password": "driver123"
}
```

**Response:**
```json
{
  "success": true,
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": {
    "id": 2,
    "username": "driver",
    "email": "driver@fooddelivery.com",
    "full_name": "Driver Test",
    "role": "driver",
    ...
  }
}
```

**Simpan token** untuk digunakan di request selanjutnya di header:
```
Authorization: Bearer <token>
```

---

## 📦 Mengambil Pesanan User

### Langkah 1: Melihat Available Deliveries (Pesanan yang Tersedia)

**Frontend:**
- Setelah login, Driver Dashboard akan otomatis menampilkan:
  - **Available Deliveries** - Daftar pesanan yang belum diambil
  - **My Active Deliveries** - Daftar pesanan yang sudah diambil driver

**Via API:**
```http
GET /api/delivery-service/drivers/{driver_id}/deliveries/available
Authorization: Bearer <token>
```

**Response:**
```json
[
  {
    "id": 1,
    "order_id": 5,
    "driver_id": null,
    "status": "pending",
    "pickup_address": "Jl. Restoran ABC No. 123",
    "delivery_address": "Jl. Customer XYZ No. 456",
    "estimated_time": 30,
    "created_at": "2024-01-15T10:00:00Z"
  },
  {
    "id": 2,
    "order_id": 6,
    "driver_id": null,
    "status": "pending",
    "pickup_address": "Jl. Restoran DEF No. 789",
    "delivery_address": "Jl. Customer UVW No. 101",
    "estimated_time": 45,
    "created_at": "2024-01-15T10:15:00Z"
  }
]
```

### Langkah 2: Mengambil Pesanan (Take Delivery)

**Frontend:**
1. Di halaman Driver Dashboard, lihat daftar **Available Deliveries**
2. Pilih pesanan yang ingin diambil
3. Klik tombol **"Take This Delivery"**
4. Konfirmasi mengambil pesanan
5. Pesanan akan otomatis pindah ke **My Active Deliveries**

**Via API:**
```http
POST /api/delivery-service/drivers/{driver_id}/deliveries/{delivery_id}/take
Authorization: Bearer <token>
```

**Response:**
```json
{
  "id": 1,
  "order_id": 5,
  "driver_id": 1,
  "status": "assigned",
  "pickup_address": "Jl. Restoran ABC No. 123",
  "delivery_address": "Jl. Customer XYZ No. 456",
  "estimated_time": 30,
  "created_at": "2024-01-15T10:00:00Z"
}
```

**Catatan:**
- `driver_id` dalam URL adalah **user_id** dari User Service (bukan Driver.id)
- Sistem akan otomatis membuat Driver record jika belum ada
- Driver akan menjadi **tidak available** setelah mengambil pesanan

---

## 📍 Update Status Delivery

Setelah mengambil pesanan, driver dapat mengupdate status delivery:

### Status Flow:
1. **assigned** → Driver baru mengambil pesanan
2. **picked_up** → Driver sudah mengambil pesanan dari restoran
3. **on_the_way** → Driver sedang dalam perjalanan ke customer
4. **delivered** → Pesanan sudah sampai ke customer (driver menjadi available lagi)

### Update Status via Frontend:

Di halaman **My Active Deliveries**, driver dapat mengklik tombol:
- **"Mark as Picked Up"** - Setelah mengambil dari restoran
- **"Mark as On The Way"** - Setelah berangkat ke customer
- **"Mark as Delivered"** - Setelah sampai ke customer

### Update Status via API:

```http
PUT /api/delivery-service/drivers/{driver_id}/deliveries/{delivery_id}/update-status
Authorization: Bearer <token>
Content-Type: application/json

{
  "status": "picked_up"  // atau "on_the_way" atau "delivered"
}
```

**Response:**
```json
{
  "id": 1,
  "order_id": 5,
  "driver_id": 1,
  "status": "picked_up",
  "pickup_address": "Jl. Restoran ABC No. 123",
  "delivery_address": "Jl. Customer XYZ No. 456",
  "estimated_time": 30,
  "created_at": "2024-01-15T10:00:00Z"
}
```

**Catatan:**
- Setelah status menjadi **"delivered"**, driver akan otomatis menjadi **available** lagi
- Order Service akan otomatis di-notify tentang perubahan status

---

## 📋 Melihat Delivery Saya

**Frontend:**
- Di halaman Driver Dashboard, bagian **My Active Deliveries** menampilkan semua delivery yang sudah diambil driver

**Via API:**
```http
GET /api/delivery-service/drivers/{driver_id}/deliveries
Authorization: Bearer <token>
```

**Response:**
```json
[
  {
    "id": 1,
    "order_id": 5,
    "driver_id": 1,
    "status": "assigned",
    "pickup_address": "Jl. Restoran ABC No. 123",
    "delivery_address": "Jl. Customer XYZ No. 456",
    "estimated_time": 30,
    "created_at": "2024-01-15T10:00:00Z"
  }
]
```

---

## 💻 Contoh Kode JavaScript (Frontend)

### Login sebagai Driver:
```javascript
// Login
const response = await authAPI.login('driver', 'driver123');

if (response.success) {
    setUserData(response.user, response.token);
    // Redirect ke driver.html
    window.location.href = 'driver.html';
}
```

### Melihat Available Deliveries:
```javascript
const user = getUserData(); // Dapatkan user dari localStorage
const deliveries = await driverAPI.getAvailableDeliveries(user.id);
console.log('Available deliveries:', deliveries);
```

### Mengambil Pesanan:
```javascript
const user = getUserData();
const deliveryId = 1; // ID delivery yang ingin diambil
await driverAPI.takeDelivery(user.id, deliveryId);
alert('Pesanan berhasil diambil!');
```

### Update Status Delivery:
```javascript
const user = getUserData();
const deliveryId = 1;
const newStatus = 'picked_up'; // atau 'on_the_way' atau 'delivered'
await driverAPI.updateDeliveryStatus(user.id, deliveryId, newStatus);
alert('Status berhasil diupdate!');
```

---

## 🔄 Flow Lengkap Driver

1. **Driver Login** → Dapat token JWT
2. **Lihat Available Deliveries** → List pesanan yang belum diambil
3. **Take Delivery** → Driver mengambil pesanan (status: assigned)
4. **Update Status: Picked Up** → Driver mengambil dari restoran
5. **Update Status: On The Way** → Driver berangkat ke customer
6. **Update Status: Delivered** → Pesanan sampai, driver available lagi

---

## ⚠️ Error Handling

### Error yang mungkin terjadi:

1. **"Authentication required"**
   - Solusi: Pastikan sudah login dan token masih valid

2. **"Driver not found. Please ensure you have a driver profile."**
   - Solusi: Sistem akan otomatis membuat driver profile, pastikan user memiliki role 'driver'

3. **"Delivery already assigned to another driver"**
   - Solusi: Pesanan sudah diambil driver lain, pilih pesanan lain

4. **"Delivery is not available"**
   - Solusi: Status delivery sudah bukan 'pending', pilih pesanan lain

5. **"Driver is not available"**
   - Solusi: Driver masih memiliki pesanan aktif, selesaikan dulu

---

## 📝 Catatan Penting

1. **Driver ID vs User ID:**
   - Di API endpoint, `driver_id` adalah **user_id** dari User Service
   - Sistem akan otomatis mapping ke Driver record di Delivery Service

2. **Auto-refresh:**
   - Driver Dashboard otomatis refresh setiap 30 detik untuk update delivery terbaru

3. **Availability:**
   - Driver menjadi **tidak available** setelah mengambil pesanan
   - Driver menjadi **available** lagi setelah status delivery menjadi "delivered"

4. **One Delivery at a Time:**
   - Driver hanya bisa mengambil 1 pesanan dalam satu waktu
   - Harus selesaikan pesanan sebelum mengambil yang baru

---

## 🧪 Testing dengan cURL

### 1. Login:
```bash
curl -X POST http://localhost:3000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"driver","password":"driver123"}'
```

### 2. Lihat Available Deliveries (gunakan token dari login):
```bash
curl -X GET "http://localhost:3000/api/delivery-service/drivers/2/deliveries/available" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

### 3. Take Delivery:
```bash
curl -X POST "http://localhost:3000/api/delivery-service/drivers/2/deliveries/1/take" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

### 4. Update Status:
```bash
curl -X PUT "http://localhost:3000/api/delivery-service/drivers/2/deliveries/1/update-status" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"status":"picked_up"}'
```

---

## 📚 API Endpoints Summary

| Method | Endpoint | Deskripsi |
|--------|----------|-----------|
| POST | `/api/auth/login` | Login driver |
| GET | `/api/delivery-service/drivers/{driver_id}/deliveries/available` | Lihat available deliveries |
| POST | `/api/delivery-service/drivers/{driver_id}/deliveries/{delivery_id}/take` | Ambil pesanan |
| GET | `/api/delivery-service/drivers/{driver_id}/deliveries` | Lihat delivery saya |
| PUT | `/api/delivery-service/drivers/{driver_id}/deliveries/{delivery_id}/update-status` | Update status delivery |

---

**Selamat menggunakan sistem driver! 🚗📦**

