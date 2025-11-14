# Food Delivery System - UTS IAE/EAI

Sistem Food Delivery berbasis SOA dengan 5 layanan yang saling berkomunikasi melalui REST API.

## Arsitektur Sistem

```
Frontend (HTML/JS) → API Gateway → Services
                                    ├── User Service
                                    ├── Restaurant Service
                                    ├── Order Service (Orchestrator)
                                    ├── Payment Service
                                    └── Delivery Service
```

## Layanan

1. **User Service** (Port 3001)
   - Otentikasi (login, register)
   - Manajemen profil user
   - Endpoint: `/users`, `/auth/*`

2. **Restaurant Service** (Port 3002)
   - Manajemen merchant/restaurant
   - Manajemen menu
   - Endpoint: `/restaurants`, `/menus`

3. **Order Service** (Port 3003)
   - Orkestrator utama
   - Membuat dan mengelola pesanan
   - Berkomunikasi dengan semua service lain
   - Endpoint: `/orders`

4. **Payment Service** (Port 3004)
   - Manajemen tagihan
   - Proses transaksi pembayaran
   - Endpoint: `/payments`, `/bills`

5. **Delivery Service** (Port 3005)
   - Manajemen driver
   - Tracking pengiriman
   - Endpoint: `/deliveries`, `/drivers`

6. **API Gateway** (Port 3000)
   - Pintu masuk terpusat
   - Routing ke semua service
   - Endpoint: `/api/*`

## Teknologi

- **Backend**: Python Flask
- **Database**: SQLite (dapat diganti MySQL/PostgreSQL)
- **Dokumentasi**: Swagger/OpenAPI
- **Frontend**: HTML, CSS, JavaScript (Vanilla)

## Setup dan Instalasi

### Prerequisites

- Python 3.8+
- pip

### Instalasi

1. Clone repository ini

2. **Setup Virtual Environment (Recommended)**

   **Windows (PowerShell):**
   ```powershell
   .\scripts\setup-venv.ps1
   ```

   **Linux/Mac:**
   ```bash
   chmod +x scripts/setup-venv.sh
   ./scripts/setup-venv.sh
   ```

   Atau manual:
   ```bash
   # Buat virtual environment
   python -m venv venv
   
   # Aktifkan (Windows)
   .\venv\Scripts\Activate.ps1
   
   # Aktifkan (Linux/Mac)
   source venv/bin/activate
   
   # Install dependencies
   pip install -r user-service/requirements.txt
   pip install -r restaurant-service/requirements.txt
   pip install -r order-service/requirements.txt
   pip install -r payment-service/requirements.txt
   pip install -r delivery-service/requirements.txt
   pip install -r api-gateway/requirements.txt
   ```

   **Catatan:** Virtual environment sangat direkomendasikan untuk mengisolasi dependencies proyek.

### Menjalankan Aplikasi

#### Windows (PowerShell)

```powershell
# Jalankan semua service sekaligus
.\scripts\start-all.ps1
```

#### Manual (Terminal terpisah)

```bash
# Terminal 1 - API Gateway
cd api-gateway
python app.py

# Terminal 2 - User Service
cd user-service
python app.py

# Terminal 3 - Restaurant Service
cd restaurant-service
python app.py

# Terminal 4 - Order Service
cd order-service
python app.py

# Terminal 5 - Payment Service
cd payment-service
python app.py

# Terminal 6 - Delivery Service
cd delivery-service
python app.py
```

### Akses Aplikasi

- **Frontend**: http://localhost:8000 (atau buka `frontend/index.html` di browser)
- **API Gateway**: http://localhost:3000
- **Swagger Documentation**:
  - User Service: http://localhost:3001/api-docs
  - Restaurant Service: http://localhost:3002/api-docs
  - Order Service: http://localhost:3003/api-docs
  - Payment Service: http://localhost:3004/api-docs
  - Delivery Service: http://localhost:3005/api-docs

## Alur Create Order

1. Frontend → API Gateway → Order Service: `POST /api/order-service/orders`
2. Order Service → User Service: Validasi user
3. Order Service → Restaurant Service: Cek menu dan stok
4. Order Service → Payment Service: Buat tagihan
5. Order Service → Delivery Service: Request driver
6. Payment Service → Order Service: Update status payment
7. Delivery Service → Order Service: Update status delivery

## Struktur Proyek

```
UTS-IAE-PROJECT/
├── api-gateway/              # API Gateway (Port 3000)
│   ├── app.py
│   ├── config.py
│   ├── requirements.txt
│   └── README.md
├── user-service/             # User Service (Port 3001)
│   ├── app.py
│   ├── models.py
│   ├── config.py
│   ├── requirements.txt
│   └── README.md
├── restaurant-service/       # Restaurant Service (Port 3002)
│   ├── app.py
│   ├── models.py
│   ├── config.py
│   ├── requirements.txt
│   └── README.md
├── order-service/            # Order Service (Port 3003)
│   ├── app.py
│   ├── models.py
│   ├── config.py
│   ├── requirements.txt
│   └── README.md
├── payment-service/          # Payment Service (Port 3004)
│   ├── app.py
│   ├── models.py
│   ├── config.py
│   ├── requirements.txt
│   └── README.md
├── delivery-service/         # Delivery Service (Port 3005)
│   ├── app.py
│   ├── models.py
│   ├── config.py
│   ├── requirements.txt
│   └── README.md
├── frontend/                 # Frontend (HTML/JS)
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── restaurants.html
│   ├── menus.html
│   ├── orders.html
│   ├── tracking.html
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── api.js
├── scripts/                  # Helper scripts
│   ├── start-all.ps1
│   └── start-all.sh
├── README.md                 # Dokumentasi utama
└── SETUP.md                  # Panduan setup
```

## Dokumentasi API

Setiap service memiliki dokumentasi Swagger yang dapat diakses melalui `/api-docs` pada port masing-masing.

## Testing

Gunakan Postman atau Swagger UI untuk testing API. Setiap service memiliki dokumentasi Swagger yang dapat diakses melalui `/api-docs`.

### Contoh Testing dengan cURL

**Login:**
```bash
curl -X POST http://localhost:3000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

**Get Restaurants:**
```bash
curl http://localhost:3000/api/restaurant-service/restaurants
```

**Create Order (dengan token):**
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

## Fitur Frontend

Frontend menggunakan tema monochrome yang elegan dengan halaman terpisah:

1. **Login/Register** - Autentikasi user
2. **Home** - Dashboard dengan daftar restaurant
3. **Restaurants** - Browse semua restaurant
4. **Menu** - Lihat menu restaurant dan add to cart
5. **My Orders** - Lihat dan kelola pesanan
6. **Track Order** - Tracking status pesanan dan delivery

## Default Data

Setelah pertama kali menjalankan service, beberapa data sample akan otomatis dibuat:

- **User**: admin/admin123
- **Restaurants**: Pizza Palace, Nasi Padang Rasa
- **Menus**: Beberapa menu sample untuk setiap restaurant
- **Drivers**: 2 driver sample

## Troubleshooting

Lihat file `SETUP.md` untuk panduan troubleshooting lengkap.

## Kontributor

- Tim UTS IAE/EAI

