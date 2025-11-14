# Setup Guide - Food Delivery System

Panduan lengkap untuk setup dan menjalankan Food Delivery System.

## Prerequisites

- Python 3.8 atau lebih tinggi
- pip (Python package manager)
- Web browser modern

## Instalasi

### 1. Clone atau Download Project

Pastikan semua file project sudah ada di direktori `UTS-IAE-PROJECT`.

### 2. Setup Virtual Environment (Recommended)

**Mengapa perlu Virtual Environment?**
- Mengisolasi dependencies proyek dari sistem Python global
- Menghindari konflik versi package
- Memudahkan deployment dan sharing project
- Best practice untuk development Python

#### Opsi A: Menggunakan Script Setup (Recommended)

**Windows (PowerShell):**
```powershell
.\scripts\setup-venv.ps1
```

**Linux/Mac:**
```bash
chmod +x scripts/setup-venv.sh
./scripts/setup-venv.sh
```

#### Opsi B: Manual Setup

**Windows (PowerShell):**
```powershell
# Buat virtual environment
python -m venv venv

# Aktifkan virtual environment
.\venv\Scripts\Activate.ps1

# Install semua dependencies
pip install -r user-service/requirements.txt
pip install -r restaurant-service/requirements.txt
pip install -r order-service/requirements.txt
pip install -r payment-service/requirements.txt
pip install -r delivery-service/requirements.txt
pip install -r api-gateway/requirements.txt
```

**Linux/Mac:**
```bash
# Buat virtual environment
python3 -m venv venv

# Aktifkan virtual environment
source venv/bin/activate

# Install semua dependencies
pip install -r user-service/requirements.txt
pip install -r restaurant-service/requirements.txt
pip install -r order-service/requirements.txt
pip install -r payment-service/requirements.txt
pip install -r delivery-service/requirements.txt
pip install -r api-gateway/requirements.txt
```

### 3. Install Dependencies Tanpa Virtual Environment (Tidak Recommended)

Jika tidak menggunakan virtual environment, install dependencies untuk setiap service:

```bash
# User Service
cd user-service
pip install -r requirements.txt
cd ..

# Restaurant Service
cd restaurant-service
pip install -r requirements.txt
cd ..

# Order Service
cd order-service
pip install -r requirements.txt
cd ..

# Payment Service
cd payment-service
pip install -r requirements.txt
cd ..

# Delivery Service
cd delivery-service
pip install -r requirements.txt
cd ..

# API Gateway
cd api-gateway
pip install -r requirements.txt
cd ..
```

**Catatan:** Menggunakan virtual environment sangat direkomendasikan untuk menghindari konflik dependencies dengan proyek Python lain di sistem Anda.

### 3. Setup Environment Variables (Opsional)

Setiap service sudah memiliki default configuration. Jika ingin mengubah, edit file `.env` di setiap service directory.

## Menjalankan Aplikasi

### Opsi 1: Menggunakan Script (Recommended)

Script akan otomatis menggunakan virtual environment jika tersedia.

#### Windows (PowerShell)

```powershell
.\scripts\start-all.ps1
```

#### Linux/Mac

```bash
chmod +x scripts/start-all.sh
./scripts/start-all.sh
```

### Opsi 2: Manual dengan Virtual Environment

**Windows (PowerShell):**
```powershell
# Aktifkan virtual environment
.\venv\Scripts\Activate.ps1

# Jalankan setiap service di terminal terpisah
cd api-gateway
python app.py
```

**Linux/Mac:**
```bash
# Aktifkan virtual environment
source venv/bin/activate

# Jalankan setiap service di terminal terpisah
cd api-gateway
python app.py
```

### Opsi 2: Manual (Terminal Terpisah)

Buka 6 terminal terpisah dan jalankan:

**Terminal 1 - API Gateway**
```bash
cd api-gateway
python app.py
```

**Terminal 2 - User Service**
```bash
cd user-service
python app.py
```

**Terminal 3 - Restaurant Service**
```bash
cd restaurant-service
python app.py
```

**Terminal 4 - Order Service**
```bash
cd order-service
python app.py
```

**Terminal 5 - Payment Service**
```bash
cd payment-service
python app.py
```

**Terminal 6 - Delivery Service**
```bash
cd delivery-service
python app.py
```

## Verifikasi

Setelah semua service berjalan, verifikasi dengan:

1. **API Gateway Health Check**: http://localhost:3000/health
2. **User Service Swagger**: http://localhost:3001/api-docs
3. **Restaurant Service Swagger**: http://localhost:3002/api-docs
4. **Order Service Swagger**: http://localhost:3003/api-docs
5. **Payment Service Swagger**: http://localhost:3004/api-docs
6. **Delivery Service Swagger**: http://localhost:3005/api-docs

## Menggunakan Frontend

1. Buka file `frontend/index.html` di web browser
2. Atau gunakan local server (opsional):
   ```bash
   cd frontend
   python -m http.server 8000
   ```
   Lalu akses: http://localhost:8000

## Default Credentials

- **Username**: `admin`
- **Password**: `admin123`

## Testing dengan Postman

1. Import collection dari folder `docs/postman/` (jika ada)
2. Atau gunakan Swagger UI untuk testing
3. Set base URL: `http://localhost:3000/api`

## Troubleshooting

### Port Already in Use

Jika port sudah digunakan, ubah PORT di file `.env` atau `config.py` setiap service.

### Database Error

Hapus file `*.db` di setiap service directory dan restart service (database akan dibuat otomatis).

### CORS Error

Pastikan semua service berjalan dan API Gateway sudah aktif.

### Service Tidak Terhubung

1. Pastikan semua service berjalan
2. Check health endpoint: http://localhost:3000/health
3. Pastikan URL service di `config.py` sudah benar

## Struktur Database

Setiap service menggunakan SQLite database terpisah:
- `user-service/user_service.db`
- `restaurant-service/restaurant_service.db`
- `order-service/order_service.db`
- `payment-service/payment_service.db`
- `delivery-service/delivery_service.db`

## API Endpoints

### Public Endpoints (tidak perlu auth)
- `POST /api/auth/login`
- `POST /api/auth/register`
- `GET /api/restaurant-service/restaurants`
- `GET /api/restaurant-service/menus`

### Protected Endpoints (perlu JWT token)
- Semua endpoint lainnya

## Alur Create Order

1. User login → dapat token
2. Browse restaurants → pilih restaurant
3. View menu → add to cart
4. Checkout → create order
5. Order Service akan:
   - Validasi user dengan User Service
   - Validasi menu dengan Restaurant Service
   - Buat bill dengan Payment Service
   - Buat delivery dengan Delivery Service
6. User bayar → Payment Service update status
7. Driver assigned → Delivery Service update status
8. Order delivered → semua status updated

## Support

Jika ada masalah, periksa:
1. Log di setiap terminal service
2. Health check endpoint
3. Swagger documentation
4. Browser console (untuk frontend)

