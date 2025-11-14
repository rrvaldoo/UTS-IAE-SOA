# Panduan Menjalankan Semua Services

Cara menjalankan semua API services dalam sekali jalan.

## 🚀 Quick Start

### Windows (PowerShell)

1. **Buka PowerShell** di folder project atau di folder `scripts`

2. **Jalankan script:**
   ```powershell
   .\scripts\start-all.ps1
   ```

   Atau jika sudah di folder `scripts`:
   ```powershell
   .\start-all.ps1
   ```

3. **Semua services akan terbuka di window terpisah**

### Linux/Mac (Bash)

1. **Buka Terminal** di folder project

2. **Beri permission execute (hanya sekali):**
   ```bash
   chmod +x scripts/start-all.sh
   ```

3. **Jalankan script:**
   ```bash
   ./scripts/start-all.sh
   ```

## 📋 Services yang Akan Berjalan

Script akan menjalankan semua services berikut:

| Service | Port | URL | Deskripsi |
|---------|------|-----|-----------|
| API Gateway | 3000 | http://localhost:3000 | Main API Gateway |
| User Service | 3001 | http://localhost:3001 | User management & auth |
| Restaurant Service | 3002 | http://localhost:3002 | Restaurant & menu |
| Order Service | 3003 | http://localhost:3003 | Order management |
| Payment Service | 3004 | http://localhost:3004 | Payment processing |
| Delivery Service | 3005 | http://localhost:3005 | Delivery & driver |
| Frontend (optional) | 8000 | http://localhost:8000 | Web frontend |

## 🔧 Options

### Windows: Tanpa Frontend

Jika tidak ingin menjalankan frontend server:

```powershell
.\scripts\start-all.ps1 -NoFrontend
```

### Linux/Mac: Tanpa Frontend

Edit file `scripts/start-all.sh` dan comment bagian frontend, atau jalankan services secara manual.

## 🛑 Menghentikan Services

### Windows

- Tutup window PowerShell masing-masing service
- Atau gunakan Task Manager untuk kill process Python

### Linux/Mac

- Tekan `Ctrl+C` di terminal untuk stop semua services
- Atau kill individual process dengan:
  ```bash
  kill <PID>
  ```

## ✅ Verifikasi Services Berjalan

Setelah script dijalankan, verifikasi dengan:

1. **Check health endpoint:**
   ```bash
   curl http://localhost:3000/health
   ```

2. **Atau buka di browser:**
   - http://localhost:3000/health
   - http://localhost:3001/health
   - http://localhost:3005/health

3. **Check API docs:**
   - http://localhost:3001/api-docs (User Service)
   - http://localhost:3005/api-docs (Delivery Service)

## 🐛 Troubleshooting

### Port Already in Use

Jika ada error "port already in use":

1. **Cari process yang menggunakan port:**
   ```powershell
   # Windows
   netstat -ano | findstr :3000
   
   # Linux/Mac
   lsof -i :3000
   ```

2. **Kill process:**
   ```powershell
   # Windows
   taskkill /PID <pid> /F
   
   # Linux/Mac
   kill <pid>
   ```

### Python Not Found

Jika error "Python not found":

1. **Install Python** (Python 3.7+)
2. **Atau buat virtual environment:**
   ```powershell
   # Windows
   .\scripts\setup-venv.ps1
   
   # Linux/Mac
   ./scripts/setup-venv.sh
   ```

### Virtual Environment Issues

Jika ada masalah dengan virtual environment:

1. **Recreate virtual environment:**
   ```powershell
   # Windows
   .\scripts\setup-venv.ps1
   
   # Linux/Mac
   ./scripts/setup-venv.sh
   ```

2. **Install dependencies:**
   ```powershell
   # Windows
   .\venv\Scripts\pip install -r api-gateway/requirements.txt
   .\venv\Scripts\pip install -r user-service/requirements.txt
   .\venv\Scripts\pip install -r delivery-service/requirements.txt
   # ... dst
   ```

## 📝 Manual Start (Alternative)

Jika script tidak bekerja, jalankan secara manual:

### Windows (PowerShell)

Buka 6 window PowerShell terpisah:

```powershell
# Window 1 - API Gateway
cd api-gateway
python app.py

# Window 2 - User Service
cd user-service
python app.py

# Window 3 - Restaurant Service
cd restaurant-service
python app.py

# Window 4 - Order Service
cd order-service
python app.py

# Window 5 - Payment Service
cd payment-service
python app.py

# Window 6 - Delivery Service
cd delivery-service
python app.py

# Window 7 - Frontend (optional)
cd frontend
python -m http.server 8000
```

### Linux/Mac (Terminal)

Buka 6 terminal terpisah atau gunakan `tmux`/`screen`:

```bash
# Terminal 1 - API Gateway
cd api-gateway
python app.py &

# Terminal 2 - User Service
cd user-service
python app.py &

# Terminal 3 - Restaurant Service
cd restaurant-service
python app.py &

# Terminal 4 - Order Service
cd order-service
python app.py &

# Terminal 5 - Payment Service
cd payment-service
python app.py &

# Terminal 6 - Delivery Service
cd delivery-service
python app.py &

# Terminal 7 - Frontend (optional)
cd frontend
python -m http.server 8000 &
```

## 🔍 Debugging Tips

1. **Check logs di setiap window PowerShell/Terminal**
2. **Lihat error message di console**
3. **Verify semua services berjalan dengan `curl http://localhost:3000/health`**
4. **Pastikan tidak ada firewall yang block port**

## 📚 Script Files

- `scripts/start-all.ps1` - Windows PowerShell script
- `scripts/start-all.sh` - Linux/Mac Bash script
- `scripts/start-frontend.ps1` - Start frontend only (Windows)
- `scripts/start-frontend.sh` - Start frontend only (Linux/Mac)

---

**Tips:** Simpan script ini di bookmark untuk referensi cepat!

