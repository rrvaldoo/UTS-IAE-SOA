# Payment Service

Service untuk manajemen pembayaran dan transaksi.

## Endpoints

### Bills
- `GET /bills` - Get all bills (optional: ?user_id=1&order_id=1)
- `GET /bills/{id}` - Get bill by ID
- `POST /bills` - Create bill

### Payments
- `POST /payments/process` - Process payment

### Transactions
- `GET /transactions` - Get all transactions (optional: ?bill_id=1)
- `GET /transactions/{id}` - Get transaction by ID

### Internal (untuk service lain)
- `POST /internal/bills/create` - Create bill
- `GET /internal/bills/order/{order_id}` - Get bill by order ID

### Health
- `GET /health` - Health check

## Dokumentasi

Swagger UI: http://localhost:3004/api-docs

