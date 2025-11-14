from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_restx import Api, Resource, fields
from models import db, Order, OrderItem
from config import Config
from datetime import datetime
import requests

app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
CORS(app)

# Initialize API documentation
api = Api(app, doc='/api-docs/', version='1.0',
          title='Order Service API',
          description='API documentation for Order Service - Order Orchestration')

# Define data models for documentation
order_item_model = api.model('OrderItem', {
    'menu_id': fields.Integer(required=True, description='Menu ID'),
    'quantity': fields.Integer(required=True, description='Quantity'),
    'price': fields.Float(description='Price (optional, will be fetched if not provided)')
})

order_model = api.model('Order', {
    'id': fields.Integer(description='Order ID'),
    'user_id': fields.Integer(description='User ID'),
    'restaurant_id': fields.Integer(description='Restaurant ID'),
    'status': fields.String(description='Order status'),
    'payment_status': fields.String(description='Payment status'),
    'delivery_status': fields.String(description='Delivery status'),
    'total_amount': fields.Float(description='Total amount'),
    'delivery_address': fields.String(description='Delivery address'),
    'items': fields.List(fields.Nested(order_item_model), description='Order items'),
    'created_at': fields.DateTime(description='Creation timestamp')
})

order_input = api.model('OrderInput', {
    'user_id': fields.Integer(required=True, description='User ID'),
    'restaurant_id': fields.Integer(required=True, description='Restaurant ID'),
    'items': fields.List(fields.Nested(order_item_model), required=True, description='Order items'),
    'delivery_address': fields.String(required=True, description='Delivery address'),
    'notes': fields.String(description='Order notes')
})

# Define namespaces
orders_ns = api.namespace('orders', description='Order operations')

def call_user_service(user_id):
    """Call User Service to validate user"""
    try:
        url = f"{app.config['USER_SERVICE_URL']}/internal/users/validate"
        response = requests.post(url, json={'user_id': user_id}, timeout=10)
        if response.status_code == 200:
            return response.json()
        print(f"User Service returned status {response.status_code}")
        return None
    except requests.exceptions.ConnectionError as e:
        print(f"Error connecting to User Service at {app.config['USER_SERVICE_URL']}: {e}")
        return None
    except Exception as e:
        print(f"Error calling User Service: {e}")
        return None

def call_restaurant_service(menu_id, quantity):
    """Call Restaurant Service to check menu and stock"""
    try:
        # Get menu details
        url = f"{app.config['RESTAURANT_SERVICE_URL']}/internal/menus/{menu_id}"
        response = requests.get(url, timeout=10)
        if response.status_code != 200:
            print(f"Restaurant Service returned status {response.status_code} for menu {menu_id}")
            return None
        
        menu = response.json()
        
        # Check stock
        stock_url = f"{app.config['RESTAURANT_SERVICE_URL']}/internal/menus/check-stock"
        stock_response = requests.post(stock_url, json={'menu_id': menu_id, 'quantity': quantity}, timeout=10)
        if stock_response.status_code == 200:
            stock_data = stock_response.json()
            if not stock_data.get('available'):
                return {'error': 'Insufficient stock', 'menu': menu}
        
        return menu
    except requests.exceptions.ConnectionError as e:
        print(f"Error connecting to Restaurant Service at {app.config['RESTAURANT_SERVICE_URL']}: {e}")
        return None
    except Exception as e:
        print(f"Error calling Restaurant Service: {e}")
        return None

def call_payment_service(order_id, user_id, amount):
    """Call Payment Service to create bill"""
    try:
        url = f"{app.config['PAYMENT_SERVICE_URL']}/internal/bills/create"
        response = requests.post(url, json={
            'order_id': order_id,
            'user_id': user_id,
            'amount': amount
        }, timeout=10)
        if response.status_code == 201:
            return response.json()
        print(f"Payment Service returned status {response.status_code}")
        return None
    except requests.exceptions.ConnectionError as e:
        print(f"Error connecting to Payment Service at {app.config['PAYMENT_SERVICE_URL']}: {e}")
        return None
    except Exception as e:
        print(f"Error calling Payment Service: {e}")
        return None

def call_delivery_service(order_id, restaurant_address, delivery_address):
    """Call Delivery Service to create delivery request"""
    try:
        url = f"{app.config['DELIVERY_SERVICE_URL']}/internal/deliveries/create"
        response = requests.post(url, json={
            'order_id': order_id,
            'pickup_address': restaurant_address,
            'delivery_address': delivery_address,
            'estimated_time': 30
        }, timeout=10)
        if response.status_code == 201:
            return response.json()
        print(f"Delivery Service returned status {response.status_code}")
        return None
    except requests.exceptions.ConnectionError as e:
        print(f"Error connecting to Delivery Service at {app.config['DELIVERY_SERVICE_URL']}: {e}")
        return None
    except Exception as e:
        print(f"Error calling Delivery Service: {e}")
        return None

def get_delivery_info(order_id):
    """Get delivery information from Delivery Service"""
    try:
        url = f"{app.config['DELIVERY_SERVICE_URL']}/internal/deliveries/order/{order_id}"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return response.json()
        return None
    except requests.exceptions.ConnectionError as e:
        print(f"Error connecting to Delivery Service: {e}")
        return None
    except Exception as e:
        print(f"Error getting delivery info: {e}")
        return None

def get_user_info(user_id):
    """Get user information from User Service"""
    try:
        url = f"{app.config['USER_SERVICE_URL']}/internal/users/{user_id}"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return response.json()
        return None
    except requests.exceptions.ConnectionError as e:
        print(f"Error connecting to User Service: {e}")
        return None
    except Exception as e:
        print(f"Error getting user info: {e}")
        return None

def get_restaurant_info(restaurant_id):
    """Get restaurant information from Restaurant Service"""
    try:
        url = f"{app.config['RESTAURANT_SERVICE_URL']}/restaurants/{restaurant_id}"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return response.json()
        return None
    except requests.exceptions.ConnectionError as e:
        print(f"Error connecting to Restaurant Service: {e}")
        return None
    except Exception as e:
        print(f"Error getting restaurant info: {e}")
        return None

@orders_ns.route('/')
class OrderList(Resource):
    @orders_ns.doc('list_orders')
    @orders_ns.param('user_id', 'Filter by user ID')
    @orders_ns.param('restaurant_id', 'Filter by restaurant ID')
    @orders_ns.marshal_list_with(order_model)
    def get(self):
        """Get all orders"""
        user_id = request.args.get('user_id', type=int)
        restaurant_id = request.args.get('restaurant_id', type=int)
        
        query = Order.query
        
        if user_id:
            query = query.filter_by(user_id=user_id)
        if restaurant_id:
            query = query.filter_by(restaurant_id=restaurant_id)
        
        orders = query.order_by(Order.created_at.desc()).all()
        # Ensure all orders have valid data
        result = []
        for order in orders:
            order_dict = order.to_dict()
            # Ensure items is always an array
            if not order_dict.get('items'):
                order_dict['items'] = []
            # Ensure total_amount is always a number
            if order_dict.get('total_amount') is None:
                order_dict['total_amount'] = 0.0
            
            # Get delivery info from Delivery Service
            delivery_info = get_delivery_info(order.id)
            if delivery_info:
                order_dict['delivery'] = delivery_info
            
            # Get user info from User Service
            user_info = get_user_info(order.user_id)
            if user_info:
                order_dict['user'] = user_info
            
            # Get restaurant info from Restaurant Service
            restaurant_info = get_restaurant_info(order.restaurant_id)
            if restaurant_info:
                order_dict['restaurant'] = restaurant_info
            
            result.append(order_dict)
        return result, 200
    
    @orders_ns.doc('create_order')
    @orders_ns.expect(order_input)
    @orders_ns.marshal_with(order_model, code=201)
    def post(self):
        """Create a new order (orchestrates with other services)"""
        data = request.get_json()
        
        # Validate input
        if not data.get('user_id') or not data.get('restaurant_id') or not data.get('items') or not data.get('delivery_address'):
            return {'error': 'user_id, restaurant_id, items, and delivery_address are required'}, 400
        
        user_id = data['user_id']
        restaurant_id = data['restaurant_id']
        items = data['items']
        delivery_address = data['delivery_address']
        
        # Step 1: Validate user
        user_data = call_user_service(user_id)
        if not user_data or not user_data.get('valid'):
            return {'error': 'Invalid user'}, 400
        
        # Step 2: Validate menus and check stock, calculate total
        total_amount = 0
        validated_items = []
        
        for item in items:
            menu_id = item.get('menu_id')
            quantity = item.get('quantity', 1)
            
            if not menu_id:
                return {'error': 'menu_id is required for all items'}, 400
            
            menu_data = call_restaurant_service(menu_id, quantity)
            if not menu_data or menu_data.get('error'):
                return {'error': menu_data.get('error', 'Menu not found or unavailable')}, 400
            
            # Use provided price or menu price
            price = item.get('price', menu_data.get('price', 0))
            subtotal = price * quantity
            total_amount += subtotal
            
            validated_items.append({
                'menu_id': menu_id,
                'menu_name': menu_data.get('name'),
                'quantity': quantity,
                'price': price,
                'subtotal': subtotal
            })
        
        # Step 3: Create order
        order = Order(
            user_id=user_id,
            restaurant_id=restaurant_id,
            status='confirmed',
            payment_status='pending',
            delivery_status='pending',
            total_amount=total_amount,
            delivery_address=delivery_address,
            notes=data.get('notes')
        )
        
        db.session.add(order)
        db.session.flush()  # Get order.id
        
        # Create order items
        for item in validated_items:
            order_item = OrderItem(
                order_id=order.id,
                menu_id=item['menu_id'],
                menu_name=item['menu_name'],
                quantity=item['quantity'],
                price=item['price'],
                subtotal=item['subtotal']
            )
            db.session.add(order_item)
        
        db.session.commit()
        
        # Step 4: Create bill in Payment Service
        bill_data = call_payment_service(order.id, user_id, total_amount)
        if bill_data:
            order.payment_status = 'pending'
        
        # Step 5: Create delivery request in Delivery Service
        # Get restaurant address from Restaurant Service
        try:
            restaurant_url = f"{app.config['RESTAURANT_SERVICE_URL']}/restaurants/{restaurant_id}"
            restaurant_response = requests.get(restaurant_url, timeout=5)
            if restaurant_response.status_code == 200:
                restaurant_data = restaurant_response.json()
                restaurant_address = restaurant_data.get('address', f"Restaurant {restaurant_id}")
            else:
                restaurant_address = f"Restaurant {restaurant_id}"
        except:
            restaurant_address = f"Restaurant {restaurant_id}"
        
        delivery_data = call_delivery_service(order.id, restaurant_address, delivery_address)
        if delivery_data:
            order.delivery_status = 'pending'
        
        db.session.commit()
        
        return order.to_dict(), 201

@orders_ns.route('/<int:id>')
@orders_ns.response(404, 'Order not found')
@orders_ns.param('id', 'The order identifier')
class OrderResource(Resource):
    @orders_ns.doc('get_order')
    @orders_ns.marshal_with(order_model)
    def get(self, id):
        """Get order by ID"""
        order = Order.query.get(id)
        if not order:
            return {'error': 'Order not found'}, 404
        
        order_dict = order.to_dict()
        # Ensure items is always an array
        if not order_dict.get('items'):
            order_dict['items'] = []
        # Ensure total_amount is always a number
        if order_dict.get('total_amount') is None:
            order_dict['total_amount'] = 0.0
        
        # Get delivery info from Delivery Service
        delivery_info = get_delivery_info(order.id)
        if delivery_info:
            order_dict['delivery'] = delivery_info
        
        # Get user info from User Service
        user_info = get_user_info(order.user_id)
        if user_info:
            order_dict['user'] = user_info
        
        return order_dict, 200
    
    @orders_ns.doc('update_order')
    @orders_ns.marshal_with(order_model)
    def put(self, id):
        """Update order by ID"""
        order = Order.query.get(id)
        if not order:
            return {'error': 'Order not found'}, 404
        
        data = request.get_json()
        
        if 'status' in data:
            order.status = data['status']
        if 'notes' in data:
            order.notes = data['notes']
        
        order.updated_at = datetime.utcnow()
        db.session.commit()
        
        return order.to_dict(), 200
    
    @orders_ns.doc('cancel_order')
    @orders_ns.marshal_with(order_model)
    def delete(self, id):
        """Cancel order by ID"""
        order = Order.query.get(id)
        if not order:
            return {'error': 'Order not found'}, 404
        
        if order.status in ['delivered', 'cancelled']:
            return {'error': 'Cannot cancel this order'}, 400
        
        order.status = 'cancelled'
        order.updated_at = datetime.utcnow()
        db.session.commit()
        
        return order.to_dict(), 200

# Internal endpoints for service communication
@app.route('/internal/orders/<int:order_id>/payment-status', methods=['PUT'])
def update_payment_status_internal(order_id):
    """Internal endpoint for Payment Service to update payment status"""
    data = request.get_json()
    status = data.get('status')
    
    order = Order.query.get(order_id)
    if not order:
        return jsonify({'error': 'Order not found'}), 404
    
    if status == 'paid':
        order.payment_status = 'paid'
        # Only update order status if it's still pending or confirmed
        if order.status in ['pending', 'confirmed']:
            order.status = 'preparing'
    elif status == 'failed':
        order.payment_status = 'failed'
        # Only cancel if order hasn't been delivered
        if order.status not in ['delivered', 'cancelled']:
            order.status = 'cancelled'
    
    order.updated_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify(order.to_dict()), 200

@app.route('/internal/orders/<int:order_id>/delivery-status', methods=['PUT'])
def update_delivery_status_internal(order_id):
    """Internal endpoint for Delivery Service to update delivery status"""
    data = request.get_json()
    status = data.get('status')
    
    order = Order.query.get(order_id)
    if not order:
        return jsonify({'error': 'Order not found'}), 404
    
    order.delivery_status = status
    
    # Update order status based on delivery status
    if status == 'assigned':
        order.status = 'ready'
    elif status == 'picked_up':
        order.status = 'out_for_delivery'
    elif status == 'delivered':
        order.status = 'delivered'
    
    order.updated_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify(order.to_dict()), 200

# Admin endpoint to get all orders with full details
@app.route('/admin/orders', methods=['GET'])
def admin_get_all_orders():
    """Admin endpoint to get all orders with delivery and user info"""
    orders = Order.query.order_by(Order.created_at.desc()).all()
    result = []
    
    for order in orders:
        order_dict = order.to_dict()
        # Ensure items is always an array
        if not order_dict.get('items'):
            order_dict['items'] = []
        # Ensure total_amount is always a number
        if order_dict.get('total_amount') is None:
            order_dict['total_amount'] = 0.0
        
        # Get delivery info from Delivery Service
        delivery_info = get_delivery_info(order.id)
        if delivery_info:
            order_dict['delivery'] = delivery_info
        
        # Get user info from User Service
        user_info = get_user_info(order.user_id)
        if user_info:
            order_dict['user'] = user_info
        
        result.append(order_dict)
    
    return jsonify(result), 200

# Health check
@app.route('/health')
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'service': app.config['SERVICE_NAME'],
        'database': 'connected' if db.engine else 'disconnected',
        'connected_services': {
            'user_service': app.config['USER_SERVICE_URL'],
            'restaurant_service': app.config['RESTAURANT_SERVICE_URL'],
            'payment_service': app.config['PAYMENT_SERVICE_URL'],
            'delivery_service': app.config['DELIVERY_SERVICE_URL']
        }
    }), 200

# Create database tables
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    
    port = app.config['PORT']
    print(f"Order Service running on http://localhost:{port}")
    print(f"Swagger docs: http://localhost:{port}/api-docs")
    app.run(host='0.0.0.0', port=port, debug=True)

