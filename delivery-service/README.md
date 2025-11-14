# Delivery Service

Service untuk manajemen driver dan pengiriman.

## Endpoints

### Drivers
- `GET /drivers` - Get all drivers (optional: ?available=true)
- `GET /drivers/{id}` - Get driver by ID
- `POST /drivers` - Create driver
- `PUT /drivers/{id}` - Update driver

### Deliveries
- `GET /deliveries` - Get all deliveries (optional: ?order_id=1&driver_id=1)
- `GET /deliveries/{id}` - Get delivery by ID
- `POST /deliveries` - Create delivery request
- `PUT /deliveries/{id}` - Update delivery

### Internal (untuk service lain)
- `POST /internal/deliveries/create` - Create delivery
- `POST /internal/deliveries/assign-driver` - Assign driver to delivery
- `GET /internal/deliveries/order/{order_id}` - Get delivery by order ID

### Health
- `GET /health` - Health check

## Dokumentasi

Swagger UI: http://localhost:3005/api-docs

