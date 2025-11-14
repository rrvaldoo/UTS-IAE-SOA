# Restaurant Service

Service untuk manajemen restaurant dan menu.

## Endpoints

### Restaurants
- `GET /restaurants` - Get all restaurants
- `GET /restaurants/{id}` - Get restaurant by ID
- `POST /restaurants` - Create restaurant
- `PUT /restaurants/{id}` - Update restaurant
- `DELETE /restaurants/{id}` - Delete restaurant

### Menus
- `GET /menus` - Get all menus (optional: ?restaurant_id=1)
- `GET /menus/{id}` - Get menu by ID
- `POST /menus` - Create menu
- `PUT /menus/{id}` - Update menu
- `DELETE /menus/{id}` - Delete menu

### Internal (untuk service lain)
- `GET /internal/menus/{menu_id}` - Get menu data
- `POST /internal/menus/check-stock` - Check menu stock
- `PUT /internal/menus/{menu_id}/update-stock` - Update menu stock

### Health
- `GET /health` - Health check

## Dokumentasi

Swagger UI: http://localhost:3002/api-docs

