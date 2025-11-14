# User Service

Service untuk manajemen user dan autentikasi dengan role-based access control (RBAC).

## Roles

Terdapat 3 role dalam sistem:
- **user**: User biasa yang dapat mengelola profil sendiri
- **admin**: Administrator yang dapat mengelola semua user
- **driver**: Driver yang dapat mengelola profil sendiri

## Endpoints

### Authentication (Public)
- `POST /auth/register` - Register user baru (default role: user)
- `POST /auth/login` - Login user

### User Management (Authenticated)

#### Profile Management (Semua role)
- `GET /users/profile` - Get current user profile
- `PUT /users/profile` - Update current user profile (tidak bisa ubah role)

#### User CRUD (Role-based access)

**Get All Users:**
- `GET /users` - Get all users (admin: semua user, user/driver: hanya diri sendiri)
- `GET /users?role=admin` - Filter users by role (admin only)

**Get User by ID:**
- `GET /users/{id}` - Get user by ID (admin: bisa akses semua, user/driver: hanya diri sendiri)

**Create User:**
- `POST /users` - Create new user (admin only)
  ```json
  {
    "username": "string",
    "email": "string",
    "password": "string",
    "full_name": "string (optional)",
    "phone": "string (optional)",
    "address": "string (optional)",
    "role": "user|admin|driver"
  }
  ```

**Update User:**
- `PUT /users/{id}` - Update user by ID (admin: bisa ubah semua user termasuk role, user/driver: hanya diri sendiri tanpa role)
  ```json
  {
    "username": "string (optional)",
    "email": "string (optional)",
    "password": "string (optional)",
    "full_name": "string (optional)",
    "phone": "string (optional)",
    "address": "string (optional)",
    "role": "user|admin|driver (optional, admin only)"
  }
  ```

**Delete User:**
- `DELETE /users/{id}` - Delete user by ID (admin only, tidak bisa delete diri sendiri)

### Internal (untuk service lain)
- `GET /internal/users/{user_id}` - Get user data
- `POST /internal/users/validate` - Validate user

### Health
- `GET /health` - Health check

## Authorization Rules

### Admin
- ✅ Dapat melihat semua user
- ✅ Dapat membuat user baru dengan role apapun
- ✅ Dapat update user manapun termasuk role
- ✅ Dapat delete user (kecuali diri sendiri)
- ✅ Dapat filter users berdasarkan role

### User/Driver
- ✅ Dapat melihat dan update profil sendiri
- ✅ Tidak dapat mengubah role sendiri
- ✅ Dapat melihat users dengan role yang sama (jika filter by role)
- ❌ Tidak dapat create, update, atau delete user lain

## Validasi

- Username: Required, unique
- Email: Required, unique, valid format
- Password: Required, minimum 6 characters
- Role: user, admin, atau driver (default: user untuk registrasi)

## Dokumentasi

Swagger UI: http://localhost:3001/api-docs

## Default Users

- **Admin:**
  - Username: `admin`
  - Password: `admin123`
  - Role: `admin`

- **Driver:**
  - Username: `driver`
  - Password: `driver123`
  - Role: `driver`

