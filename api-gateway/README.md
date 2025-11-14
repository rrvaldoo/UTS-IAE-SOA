# API Gateway

Pintu masuk terpusat untuk semua service.

## Routes

- `/api/user-service/*` - User Service
- `/api/restaurant-service/*` - Restaurant Service
- `/api/order-service/*` - Order Service
- `/api/payment-service/*` - Payment Service
- `/api/delivery-service/*` - Delivery Service
- `/api/auth/*` - Authentication (forwarded to User Service)
- `/health` - Health check

## Authentication

Kebanyakan endpoint memerlukan JWT token di header:
```
Authorization: Bearer <token>
```

Endpoint yang tidak memerlukan auth:
- `/api/auth/login`
- `/api/auth/register`
- `/api/restaurant-service/*` (public)
- `/health`

