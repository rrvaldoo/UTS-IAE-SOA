# Order Service

Service orkestrator untuk manajemen pesanan. Service ini berkomunikasi dengan semua service lain.

## Endpoints

### Orders
- `GET /orders` - Get all orders (optional: ?user_id=1&restaurant_id=1)
- `GET /orders/{id}` - Get order by ID
- `POST /orders` - Create new order (orchestrates with other services)
- `PUT /orders/{id}` - Update order
- `DELETE /orders/{id}` - Cancel order

### Internal (untuk service lain)
- `PUT /internal/orders/{order_id}/payment-status` - Update payment status
- `PUT /internal/orders/{order_id}/delivery-status` - Update delivery status

### Health
- `GET /health` - Health check

## Alur Create Order

1. Validasi user dengan User Service
2. Validasi menu dan cek stok dengan Restaurant Service
3. Buat order di database
4. Buat bill dengan Payment Service
5. Buat delivery request dengan Delivery Service

## Dokumentasi

Swagger UI: http://localhost:3003/api-docs

