from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_restx import Api, Resource, fields
from models import db, Restaurant, Menu
from config import Config
from datetime import datetime

app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
CORS(app)

# Initialize API documentation
api = Api(app, doc='/api-docs/', version='1.0',
          title='Restaurant Service API',
          description='API documentation for Restaurant Service - Restaurant and Menu Management')

# Define data models for documentation
restaurant_model = api.model('Restaurant', {
    'id': fields.Integer(description='Restaurant ID'),
    'name': fields.String(description='Restaurant name'),
    'description': fields.String(description='Restaurant description'),
    'address': fields.String(description='Restaurant address'),
    'phone': fields.String(description='Phone number'),
    'email': fields.String(description='Email'),
    'cuisine_type': fields.String(description='Cuisine type'),
    'rating': fields.Float(description='Rating'),
    'is_active': fields.Boolean(description='Is active'),
    'created_at': fields.DateTime(description='Creation timestamp')
})

restaurant_input = api.model('RestaurantInput', {
    'name': fields.String(required=True, description='Restaurant name'),
    'description': fields.String(description='Restaurant description'),
    'address': fields.String(required=True, description='Restaurant address'),
    'phone': fields.String(description='Phone number'),
    'email': fields.String(description='Email'),
    'cuisine_type': fields.String(description='Cuisine type'),
    'rating': fields.Float(description='Rating'),
    'is_active': fields.Boolean(description='Is active')
})

menu_model = api.model('Menu', {
    'id': fields.Integer(description='Menu ID'),
    'restaurant_id': fields.Integer(description='Restaurant ID'),
    'name': fields.String(description='Menu name'),
    'description': fields.String(description='Menu description'),
    'price': fields.Float(description='Price'),
    'category': fields.String(description='Category'),
    'image_url': fields.String(description='Image URL'),
    'is_available': fields.Boolean(description='Is available'),
    'stock': fields.Integer(description='Stock quantity'),
    'created_at': fields.DateTime(description='Creation timestamp')
})

menu_input = api.model('MenuInput', {
    'restaurant_id': fields.Integer(required=True, description='Restaurant ID'),
    'name': fields.String(required=True, description='Menu name'),
    'description': fields.String(description='Menu description'),
    'price': fields.Float(required=True, description='Price'),
    'category': fields.String(description='Category'),
    'image_url': fields.String(description='Image URL'),
    'is_available': fields.Boolean(description='Is available'),
    'stock': fields.Integer(description='Stock quantity')
})

# Define namespaces
restaurants_ns = api.namespace('restaurants', description='Restaurant operations')
menus_ns = api.namespace('menus', description='Menu operations')

@restaurants_ns.route('/')
class RestaurantList(Resource):
    @restaurants_ns.doc('list_restaurants')
    @restaurants_ns.marshal_list_with(restaurant_model)
    def get(self):
        """Get all restaurants"""
        restaurants = Restaurant.query.filter_by(is_active=True).all()
        return [restaurant.to_dict() for restaurant in restaurants], 200
    
    @restaurants_ns.doc('create_restaurant')
    @restaurants_ns.expect(restaurant_input)
    @restaurants_ns.marshal_with(restaurant_model, code=201)
    def post(self):
        """Create a new restaurant"""
        data = request.get_json()
        
        if not data.get('name') or not data.get('address'):
            return {'error': 'Name and address are required'}, 400
        
        restaurant = Restaurant(
            name=data['name'],
            description=data.get('description'),
            address=data['address'],
            phone=data.get('phone'),
            email=data.get('email'),
            cuisine_type=data.get('cuisine_type'),
            rating=data.get('rating', 0.0),
            is_active=data.get('is_active', True)
        )
        
        db.session.add(restaurant)
        db.session.commit()
        
        return restaurant.to_dict(), 201

@restaurants_ns.route('/<int:id>')
@restaurants_ns.response(404, 'Restaurant not found')
@restaurants_ns.param('id', 'The restaurant identifier')
class RestaurantResource(Resource):
    @restaurants_ns.doc('get_restaurant')
    @restaurants_ns.marshal_with(restaurant_model)
    def get(self, id):
        """Get restaurant by ID"""
        restaurant = Restaurant.query.get(id)
        if not restaurant:
            return {'error': 'Restaurant not found'}, 404
        return restaurant.to_dict(), 200
    
    @restaurants_ns.doc('update_restaurant')
    @restaurants_ns.expect(restaurant_input)
    @restaurants_ns.marshal_with(restaurant_model)
    def put(self, id):
        """Update restaurant by ID"""
        restaurant = Restaurant.query.get(id)
        if not restaurant:
            return {'error': 'Restaurant not found'}, 404
        
        data = request.get_json()
        
        if 'name' in data:
            restaurant.name = data['name']
        if 'description' in data:
            restaurant.description = data['description']
        if 'address' in data:
            restaurant.address = data['address']
        if 'phone' in data:
            restaurant.phone = data['phone']
        if 'email' in data:
            restaurant.email = data['email']
        if 'cuisine_type' in data:
            restaurant.cuisine_type = data['cuisine_type']
        if 'rating' in data:
            restaurant.rating = data['rating']
        if 'is_active' in data:
            restaurant.is_active = data['is_active']
        
        restaurant.updated_at = datetime.utcnow()
        db.session.commit()
        
        return restaurant.to_dict(), 200
    
    @restaurants_ns.doc('delete_restaurant')
    @restaurants_ns.response(204, 'Restaurant deleted')
    def delete(self, id):
        """Delete restaurant by ID"""
        restaurant = Restaurant.query.get(id)
        if not restaurant:
            return {'error': 'Restaurant not found'}, 404
        
        db.session.delete(restaurant)
        db.session.commit()
        return '', 204

@menus_ns.route('/')
class MenuList(Resource):
    @menus_ns.doc('list_menus')
    @menus_ns.param('restaurant_id', 'Filter by restaurant ID')
    @menus_ns.marshal_list_with(menu_model)
    def get(self):
        """Get all menus"""
        restaurant_id = request.args.get('restaurant_id', type=int)
        
        if restaurant_id:
            # Strictly filter by restaurant_id
            menus = Menu.query.filter(
                Menu.restaurant_id == restaurant_id,
                Menu.is_available == True
            ).all()
        else:
            menus = Menu.query.filter_by(is_available=True).all()
        
        return [menu.to_dict() for menu in menus], 200
    
    @menus_ns.doc('create_menu')
    @menus_ns.expect(menu_input)
    @menus_ns.marshal_with(menu_model, code=201)
    def post(self):
        """Create a new menu"""
        data = request.get_json()
        
        if not data.get('name') or not data.get('price') or not data.get('restaurant_id'):
            return {'error': 'Name, price, and restaurant_id are required'}, 400
        
        # Verify restaurant exists
        restaurant = Restaurant.query.get(data['restaurant_id'])
        if not restaurant:
            return {'error': 'Restaurant not found'}, 404
        
        menu = Menu(
            restaurant_id=data['restaurant_id'],
            name=data['name'],
            description=data.get('description'),
            price=data['price'],
            category=data.get('category'),
            image_url=data.get('image_url'),
            is_available=data.get('is_available', True),
            stock=data.get('stock', 0)
        )
        
        db.session.add(menu)
        db.session.commit()
        
        return menu.to_dict(), 201

@menus_ns.route('/<int:id>')
@menus_ns.response(404, 'Menu not found')
@menus_ns.param('id', 'The menu identifier')
class MenuResource(Resource):
    @menus_ns.doc('get_menu')
    @menus_ns.marshal_with(menu_model)
    def get(self, id):
        """Get menu by ID"""
        menu = Menu.query.get(id)
        if not menu:
            return {'error': 'Menu not found'}, 404
        return menu.to_dict(), 200
    
    @menus_ns.doc('update_menu')
    @menus_ns.expect(menu_input)
    @menus_ns.marshal_with(menu_model)
    def put(self, id):
        """Update menu by ID"""
        menu = Menu.query.get(id)
        if not menu:
            return {'error': 'Menu not found'}, 404
        
        data = request.get_json()
        
        if 'name' in data:
            menu.name = data['name']
        if 'description' in data:
            menu.description = data['description']
        if 'price' in data:
            menu.price = data['price']
        if 'category' in data:
            menu.category = data['category']
        if 'image_url' in data:
            menu.image_url = data['image_url']
        if 'is_available' in data:
            menu.is_available = data['is_available']
        if 'stock' in data:
            menu.stock = data['stock']
        
        menu.updated_at = datetime.utcnow()
        db.session.commit()
        
        return menu.to_dict(), 200
    
    @menus_ns.doc('delete_menu')
    @menus_ns.response(204, 'Menu deleted')
    def delete(self, id):
        """Delete menu by ID"""
        menu = Menu.query.get(id)
        if not menu:
            return {'error': 'Menu not found'}, 404
        
        db.session.delete(menu)
        db.session.commit()
        return '', 204

# Internal endpoints for service communication
@app.route('/internal/menus/<int:menu_id>', methods=['GET'])
def get_menu_internal(menu_id):
    """Internal endpoint for other services"""
    menu = Menu.query.get(menu_id)
    if not menu:
        return jsonify({'error': 'Menu not found'}), 404
    return jsonify(menu.to_dict()), 200

@app.route('/internal/menus/check-stock', methods=['POST'])
def check_stock_internal():
    """Internal endpoint to check menu stock"""
    data = request.get_json()
    menu_id = data.get('menu_id')
    quantity = data.get('quantity', 1)
    
    if not menu_id:
        return jsonify({'error': 'menu_id is required'}), 400
    
    menu = Menu.query.get(menu_id)
    if not menu:
        return jsonify({'error': 'Menu not found'}), 404
    
    if not menu.is_available:
        return jsonify({'available': False, 'error': 'Menu is not available'}), 200
    
    # If stock is 0, it means unlimited
    if menu.stock == 0:
        return jsonify({'available': True, 'stock': 'unlimited'}), 200
    
    if menu.stock >= quantity:
        return jsonify({'available': True, 'stock': menu.stock}), 200
    else:
        return jsonify({'available': False, 'stock': menu.stock, 'error': 'Insufficient stock'}), 200

@app.route('/internal/menus/<int:menu_id>/update-stock', methods=['PUT'])
def update_stock_internal(menu_id):
    """Internal endpoint to update menu stock"""
    data = request.get_json()
    quantity = data.get('quantity', 0)
    operation = data.get('operation', 'decrease')  # 'decrease' or 'increase'
    
    menu = Menu.query.get(menu_id)
    if not menu:
        return jsonify({'error': 'Menu not found'}), 404
    
    if operation == 'decrease':
        if menu.stock > 0:  # Only update if stock is tracked
            menu.stock = max(0, menu.stock - quantity)
    elif operation == 'increase':
        if menu.stock > 0:  # Only update if stock is tracked
            menu.stock += quantity
    
    menu.updated_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify(menu.to_dict()), 200

# Health check
@app.route('/health')
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'service': app.config['SERVICE_NAME'],
        'database': 'connected' if db.engine else 'disconnected'
    }), 200

# Create database tables
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        
        # Create sample data if database is empty
        if Restaurant.query.count() == 0:
            # Create sample restaurants
            restaurant1 = Restaurant(
                name='Pizza Palace',
                description='Best pizza in town',
                address='123 Main Street',
                phone='081234567890',
                email='info@pizzapalace.com',
                cuisine_type='Italian',
                rating=4.5,
                is_active=True
            )
            
            restaurant2 = Restaurant(
                name='Nasi Padang Rasa',
                description='Authentic Padang cuisine',
                address='456 Food Street',
                phone='081234567891',
                email='info@nasipadang.com',
                cuisine_type='Indonesian',
                rating=4.8,
                is_active=True
            )
            
            db.session.add(restaurant1)
            db.session.add(restaurant2)
            db.session.commit()
            
            # Create sample menus
            menu1 = Menu(
                restaurant_id=1,
                name='Margherita Pizza',
                description='Classic pizza with tomato and mozzarella',
                price=75000,
                category='Main Course',
                is_available=True,
                stock=10
            )
            
            menu2 = Menu(
                restaurant_id=1,
                name='Pepperoni Pizza',
                description='Pizza with pepperoni and cheese',
                price=85000,
                category='Main Course',
                is_available=True,
                stock=8
            )
            
            menu3 = Menu(
                restaurant_id=2,
                name='Rendang',
                description='Spicy beef rendang',
                price=35000,
                category='Main Course',
                is_available=True,
                stock=20
            )
            
            menu4 = Menu(
                restaurant_id=2,
                name='Ayam Pop',
                description='Fried chicken with Padang spices',
                price=30000,
                category='Main Course',
                is_available=True,
                stock=15
            )
            
            db.session.add_all([menu1, menu2, menu3, menu4])
            db.session.commit()
            print("Sample restaurants and menus created")
    
    port = app.config['PORT']
    print(f"Restaurant Service running on http://localhost:{port}")
    print(f"Swagger docs: http://localhost:{port}/api-docs")
    app.run(host='0.0.0.0', port=port, debug=True)

