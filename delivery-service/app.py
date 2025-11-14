from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_restx import Api, Resource, fields
from models import db, Driver, Delivery
from config import Config
from datetime import datetime, timedelta
import requests

app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
CORS(app)

# Ensure all responses are JSON
@app.after_request
def after_request(response):
    """Ensure all responses have JSON content type for API endpoints"""
    # Skip for static files, swagger docs, and health check
    if request.path.startswith('/static/') or request.path.startswith('/api-docs/') or request.path.startswith('/swagger') or request.path == '/health':
        return response
    
    # For API endpoints, ensure JSON content type
    # Only modify if it's not already set to JSON or if it's HTML (error case)
    if response.content_type in ('text/html; charset=utf-8', 'text/html', None):
        # Only change if we have data and it looks like JSON
        if response.data:
            try:
                import json
                # Try to parse - if successful, it's JSON
                decoded = response.data.decode('utf-8')
                if decoded.strip().startswith('{') or decoded.strip().startswith('['):
                    json.loads(decoded)  # Verify it's valid JSON
                    response.content_type = 'application/json'
                    response.headers['Content-Type'] = 'application/json; charset=utf-8'
            except (json.JSONDecodeError, UnicodeDecodeError):
                # Not JSON or invalid - leave as is (might be an intentional HTML response)
                pass
    
    # Ensure charset is set for JSON responses
    if 'application/json' in (response.content_type or ''):
        response.headers['Content-Type'] = 'application/json; charset=utf-8'
    
    return response

# Initialize API documentation
api = Api(app, doc='/api-docs/', version='1.0',
          title='Delivery Service API',
          description='API documentation for Delivery Service - Driver and Delivery Management')

# Define data models for documentation
driver_model = api.model('Driver', {
    'id': fields.Integer(description='Driver ID'),
    'name': fields.String(description='Driver name'),
    'phone': fields.String(description='Phone number'),
    'vehicle_type': fields.String(description='Vehicle type'),
    'vehicle_number': fields.String(description='Vehicle number'),
    'is_available': fields.Boolean(description='Is available'),
    'current_latitude': fields.Float(description='Current latitude'),
    'current_longitude': fields.Float(description='Current longitude'),
    'created_at': fields.DateTime(description='Creation timestamp')
})

driver_input = api.model('DriverInput', {
    'name': fields.String(required=True, description='Driver name'),
    'phone': fields.String(required=True, description='Phone number'),
    'vehicle_type': fields.String(description='Vehicle type'),
    'vehicle_number': fields.String(description='Vehicle number'),
    'is_available': fields.Boolean(description='Is available'),
    'current_latitude': fields.Float(description='Current latitude'),
    'current_longitude': fields.Float(description='Current longitude')
})

delivery_model = api.model('Delivery', {
    'id': fields.Integer(description='Delivery ID'),
    'order_id': fields.Integer(description='Order ID'),
    'driver_id': fields.Integer(description='Driver ID'),
    'status': fields.String(description='Status'),
    'pickup_address': fields.String(description='Pickup address'),
    'delivery_address': fields.String(description='Delivery address'),
    'estimated_time': fields.Integer(description='Estimated time in minutes'),
    'actual_delivery_time': fields.DateTime(description='Actual delivery time'),
    'created_at': fields.DateTime(description='Creation timestamp')
})

delivery_input = api.model('DeliveryInput', {
    'order_id': fields.Integer(required=True, description='Order ID'),
    'pickup_address': fields.String(required=True, description='Pickup address'),
    'delivery_address': fields.String(required=True, description='Delivery address'),
    'pickup_latitude': fields.Float(description='Pickup latitude'),
    'pickup_longitude': fields.Float(description='Pickup longitude'),
    'delivery_latitude': fields.Float(description='Delivery latitude'),
    'delivery_longitude': fields.Float(description='Delivery longitude'),
    'estimated_time': fields.Integer(description='Estimated time in minutes')
})

# Define namespaces
drivers_ns = api.namespace('drivers', description='Driver operations')
deliveries_ns = api.namespace('deliveries', description='Delivery operations')

def notify_order_service(order_id, status):
    """Notify Order Service about delivery status update"""
    try:
        url = f"{app.config['ORDER_SERVICE_URL']}/internal/orders/{order_id}/delivery-status"
        response = requests.put(url, json={'status': status}, timeout=5)
        return response.status_code == 200
    except Exception as e:
        print(f"Failed to notify Order Service: {e}")
        return False

@drivers_ns.route('/')
class DriverList(Resource):
    @drivers_ns.doc('list_drivers')
    @drivers_ns.param('available', 'Filter by availability')
    @drivers_ns.marshal_list_with(driver_model)
    def get(self):
        """Get all drivers"""
        available = request.args.get('available', type=bool)
        
        if available is not None:
            drivers = Driver.query.filter_by(is_available=available).all()
        else:
            drivers = Driver.query.all()
        
        return [driver.to_dict() for driver in drivers], 200
    
    @drivers_ns.doc('create_driver')
    @drivers_ns.expect(driver_input)
    @drivers_ns.marshal_with(driver_model, code=201)
    def post(self):
        """Create a new driver"""
        data = request.get_json()
        
        if not data.get('name') or not data.get('phone'):
            return {'error': 'Name and phone are required'}, 400
        
        driver = Driver(
            name=data['name'],
            phone=data['phone'],
            vehicle_type=data.get('vehicle_type', 'motorcycle'),
            vehicle_number=data.get('vehicle_number'),
            is_available=data.get('is_available', True),
            current_latitude=data.get('current_latitude'),
            current_longitude=data.get('current_longitude')
        )
        
        db.session.add(driver)
        db.session.commit()
        
        return driver.to_dict(), 201

@drivers_ns.route('/<int:id>')
@drivers_ns.response(404, 'Driver not found')
@drivers_ns.param('id', 'The driver identifier')
class DriverResource(Resource):
    @drivers_ns.doc('get_driver')
    @drivers_ns.marshal_with(driver_model)
    def get(self, id):
        """Get driver by ID"""
        driver = Driver.query.get(id)
        if not driver:
            return {'error': 'Driver not found'}, 404
        return driver.to_dict(), 200
    
    @drivers_ns.doc('update_driver')
    @drivers_ns.expect(driver_input)
    @drivers_ns.marshal_with(driver_model)
    def put(self, id):
        """Update driver by ID"""
        driver = Driver.query.get(id)
        if not driver:
            return {'error': 'Driver not found'}, 404
        
        data = request.get_json()
        
        if 'name' in data:
            driver.name = data['name']
        if 'phone' in data:
            driver.phone = data['phone']
        if 'vehicle_type' in data:
            driver.vehicle_type = data['vehicle_type']
        if 'vehicle_number' in data:
            driver.vehicle_number = data['vehicle_number']
        if 'is_available' in data:
            driver.is_available = data['is_available']
        if 'current_latitude' in data:
            driver.current_latitude = data['current_latitude']
        if 'current_longitude' in data:
            driver.current_longitude = data['current_longitude']
        
        driver.updated_at = datetime.utcnow()
        db.session.commit()
        
        return driver.to_dict(), 200

@deliveries_ns.route('/')
class DeliveryList(Resource):
    @deliveries_ns.doc('list_deliveries')
    @deliveries_ns.param('order_id', 'Filter by order ID')
    @deliveries_ns.param('driver_id', 'Filter by driver ID')
    @deliveries_ns.marshal_list_with(delivery_model)
    def get(self):
        """Get all deliveries"""
        order_id = request.args.get('order_id', type=int)
        driver_id = request.args.get('driver_id', type=int)
        
        query = Delivery.query
        
        if order_id:
            query = query.filter_by(order_id=order_id)
        if driver_id:
            query = query.filter_by(driver_id=driver_id)
        
        deliveries = query.all()
        return [delivery.to_dict() for delivery in deliveries], 200
    
    @deliveries_ns.doc('create_delivery')
    @deliveries_ns.expect(delivery_input)
    @deliveries_ns.marshal_with(delivery_model, code=201)
    def post(self):
        """Create a new delivery request"""
        data = request.get_json()
        
        if not data.get('order_id') or not data.get('pickup_address') or not data.get('delivery_address'):
            return {'error': 'order_id, pickup_address, and delivery_address are required'}, 400
        
        # Check if delivery already exists for this order
        existing_delivery = Delivery.query.filter_by(order_id=data['order_id']).first()
        if existing_delivery:
            return {'error': 'Delivery already exists for this order'}, 400
        
        delivery = Delivery(
            order_id=data['order_id'],
            pickup_address=data['pickup_address'],
            delivery_address=data['delivery_address'],
            pickup_latitude=data.get('pickup_latitude'),
            pickup_longitude=data.get('pickup_longitude'),
            delivery_latitude=data.get('delivery_latitude'),
            delivery_longitude=data.get('delivery_longitude'),
            estimated_time=data.get('estimated_time', 30),
            status='pending'
        )
        
        db.session.add(delivery)
        db.session.commit()
        
        return delivery.to_dict(), 201

@deliveries_ns.route('/<int:id>')
@deliveries_ns.response(404, 'Delivery not found')
@deliveries_ns.param('id', 'The delivery identifier')
class DeliveryResource(Resource):
    @deliveries_ns.doc('get_delivery')
    @deliveries_ns.marshal_with(delivery_model)
    def get(self, id):
        """Get delivery by ID"""
        delivery = Delivery.query.get(id)
        if not delivery:
            return {'error': 'Delivery not found'}, 404
        return delivery.to_dict(), 200
    
    @deliveries_ns.doc('update_delivery')
    @deliveries_ns.expect(delivery_input)
    @deliveries_ns.marshal_with(delivery_model)
    def put(self, id):
        """Update delivery by ID"""
        delivery = Delivery.query.get(id)
        if not delivery:
            return {'error': 'Delivery not found'}, 404
        
        data = request.get_json()
        
        if 'status' in data:
            old_status = delivery.status
            delivery.status = data['status']
            
            # Notify Order Service if status changed
            if old_status != data['status']:
                notify_order_service(delivery.order_id, data['status'])
            
            # If delivered, set actual delivery time
            if data['status'] == 'delivered' and not delivery.actual_delivery_time:
                delivery.actual_delivery_time = datetime.utcnow()
        
        if 'driver_id' in data:
            delivery.driver_id = data['driver_id']
            if delivery.driver:
                delivery.driver.is_available = False
                delivery.status = 'assigned'
                notify_order_service(delivery.order_id, 'assigned')
        
        if 'estimated_time' in data:
            delivery.estimated_time = data['estimated_time']
        
        delivery.updated_at = datetime.utcnow()
        db.session.commit()
        
        return delivery.to_dict(), 200

# Internal endpoints for service communication
@app.route('/internal/deliveries/create', methods=['POST'])
def create_delivery_internal():
    """Internal endpoint for other services to create delivery"""
    data = request.get_json()
    
    if not data.get('order_id') or not data.get('pickup_address') or not data.get('delivery_address'):
        return jsonify({'error': 'order_id, pickup_address, and delivery_address are required'}), 400
    
    # Check if delivery already exists
    existing_delivery = Delivery.query.filter_by(order_id=data['order_id']).first()
    if existing_delivery:
        return jsonify(existing_delivery.to_dict()), 200
    
    delivery = Delivery(
        order_id=data['order_id'],
        pickup_address=data['pickup_address'],
        delivery_address=data['delivery_address'],
        pickup_latitude=data.get('pickup_latitude'),
        pickup_longitude=data.get('pickup_longitude'),
        delivery_latitude=data.get('delivery_latitude'),
        delivery_longitude=data.get('delivery_longitude'),
        estimated_time=data.get('estimated_time', 30),
        status='pending'
    )
    
    db.session.add(delivery)
    db.session.commit()
    
    return jsonify(delivery.to_dict()), 201

@app.route('/internal/deliveries/assign-driver', methods=['POST'])
def assign_driver_internal():
    """Internal endpoint to assign driver to delivery"""
    data = request.get_json()
    order_id = data.get('order_id')
    
    if not order_id:
        return jsonify({'error': 'order_id is required'}), 400
    
    delivery = Delivery.query.filter_by(order_id=order_id).first()
    if not delivery:
        return jsonify({'error': 'Delivery not found'}), 404
    
    # Find available driver
    driver = Driver.query.filter_by(is_available=True).first()
    if not driver:
        return jsonify({'error': 'No available driver'}), 404
    
    delivery.driver_id = driver.id
    delivery.status = 'assigned'
    driver.is_available = False
    
    db.session.commit()
    
    notify_order_service(order_id, 'assigned')
    
    return jsonify(delivery.to_dict()), 200

@app.route('/internal/deliveries/order/<int:order_id>', methods=['GET'])
def get_delivery_by_order_internal(order_id):
    """Internal endpoint to get delivery by order ID"""
    delivery = Delivery.query.filter_by(order_id=order_id).first()
    if not delivery:
        return jsonify({'error': 'Delivery not found'}), 404
    return jsonify(delivery.to_dict()), 200

# Driver endpoints
@app.route('/drivers/<int:driver_id>/deliveries', methods=['GET'])
def get_driver_deliveries(driver_id):
    """Get all deliveries for a specific driver
    Note: driver_id here is user_id from User Service
    We need to find the Driver record for this user
    """
    try:
        driver = None
        user_service_url = app.config.get('USER_SERVICE_URL', 'http://localhost:3001')
        
        # Try to find Driver record by matching user info
        try:
            user_response = requests.get(
                f"{user_service_url}/internal/users/{driver_id}", 
                timeout=10
            )
            if user_response.status_code == 200:
                user_data = user_response.json()
                # Find Driver record by name matching
                driver = Driver.query.filter(
                    (Driver.name == user_data.get('full_name')) | 
                    (Driver.name == user_data.get('username'))
                ).first()
        except Exception as e:
            print(f"Error getting user info: {e}")
        
        # Fallback: try to find by driver_id directly (in case driver_id is actually Driver.id)
        if not driver:
            driver = Driver.query.get(driver_id)
        
        if driver:
            deliveries = Delivery.query.filter_by(driver_id=driver.id).order_by(Delivery.created_at.desc()).all()
            return jsonify([delivery.to_dict() for delivery in deliveries]), 200
        
        # Return empty list if no driver found
        return jsonify([]), 200
    except Exception as e:
        print(f"Error getting driver deliveries: {e}")
        return jsonify({'error': 'Failed to get driver deliveries', 'detail': str(e)}), 500

@app.route('/drivers/<int:driver_id>/deliveries/available', methods=['GET'])
def get_available_deliveries(driver_id):
    """Get available deliveries (pending, not assigned) for driver to take"""
    try:
        deliveries = Delivery.query.filter_by(status='pending', driver_id=None).order_by(Delivery.created_at.desc()).all()
        return jsonify([delivery.to_dict() for delivery in deliveries]), 200
    except Exception as e:
        print(f"Error getting available deliveries: {e}")
        return jsonify({'error': 'Failed to get available deliveries', 'detail': str(e)}), 500

@app.route('/drivers/<int:driver_id>/deliveries/<int:delivery_id>/take', methods=['POST', 'OPTIONS'])
def driver_take_delivery(driver_id, delivery_id):
    """Driver takes/assigns a delivery to themselves
    Note: driver_id here is the user_id from User Service (user with role driver)
    We need to find or create a Driver record for this user_id
    """
    import sys
    import traceback
    
    # Handle OPTIONS request for CORS
    if request.method == 'OPTIONS':
        try:
            response = jsonify({})
            response.headers['Access-Control-Allow-Origin'] = '*'
            response.headers['Access-Control-Allow-Methods'] = 'POST, OPTIONS'
            response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
            return response
        except Exception as e:
            print(f"[TAKE DELIVERY] ERROR in OPTIONS handler: {e}", flush=True)
            traceback.print_exc()
            sys.stdout.flush()
            from flask import Response
            return Response('{}', status=200, mimetype='application/json')
    
    # LOGGING - Pastikan ini dijalankan!
    sys.stdout.flush()  # Force flush output
    print(f"\n{'='*60}", flush=True)
    print(f"[TAKE DELIVERY] ENDPOINT CALLED! driver_id={driver_id}, delivery_id={delivery_id}", flush=True)
    print(f"[TAKE DELIVERY] Request method: {request.method}", flush=True)
    print(f"[TAKE DELIVERY] Request path: {request.path}", flush=True)
    print(f"[TAKE DELIVERY] Request URL: {request.url}", flush=True)
    print(f"[TAKE DELIVERY] Request headers: {dict(request.headers)}", flush=True)
    if request.is_json:
        try:
            body = request.get_json()
            print(f"[TAKE DELIVERY] Request body: {body}", flush=True)
        except Exception as e:
            print(f"[TAKE DELIVERY] Error parsing JSON body: {e}", flush=True)
    else:
        raw_body = request.get_data(as_text=True)
        print(f"[TAKE DELIVERY] Request body (raw): '{raw_body}' (length: {len(raw_body)})", flush=True)
    print(f"{'='*60}", flush=True)
    
    try:
        print(f"[TAKE DELIVERY] Entering try block...", flush=True)
        sys.stdout.flush()
        print(f"[TAKE DELIVERY] Processing request: driver_id={driver_id}, delivery_id={delivery_id}", flush=True)
        sys.stdout.flush()
        
        print(f"[TAKE DELIVERY] Querying database for delivery_id={delivery_id}...", flush=True)
        sys.stdout.flush()
        delivery = Delivery.query.get(delivery_id)
        print(f"[TAKE DELIVERY] Delivery query result: {delivery}", flush=True)
        sys.stdout.flush()
        
        if not delivery:
            print(f"[TAKE DELIVERY] ERROR: Delivery {delivery_id} not found", flush=True)
            sys.stdout.flush()
            error_response = {
                'error': 'Delivery not found',
                'detail': f'Delivery with ID {delivery_id} does not exist'
            }
            print(f"[TAKE DELIVERY] Returning 404 response: {error_response}")
            response = jsonify(error_response)
            response.headers['Content-Type'] = 'application/json; charset=utf-8'
            print(f"[TAKE DELIVERY] Response status: 404, Content-Type: {response.headers.get('Content-Type')}")
            print(f"[TAKE DELIVERY] Response data length: {len(response.data)} bytes")
            return response, 404
        
        print(f"[TAKE DELIVERY] Delivery found: order_id={delivery.order_id}, status={delivery.status}, driver_id={delivery.driver_id}")
        
        if delivery.driver_id is not None:
            print(f"[TAKE DELIVERY] ERROR: Delivery {delivery_id} already assigned to driver {delivery.driver_id}")
            error_response = {
                'error': 'Delivery already assigned',
                'detail': f'This delivery is already assigned to another driver (driver_id: {delivery.driver_id})'
            }
            print(f"[TAKE DELIVERY] Returning 400 response: {error_response}")
            response = jsonify(error_response)
            response.headers['Content-Type'] = 'application/json; charset=utf-8'
            print(f"[TAKE DELIVERY] Response status: 400, Content-Type: {response.headers.get('Content-Type')}")
            print(f"[TAKE DELIVERY] Response data length: {len(response.data)} bytes")
            return response, 400
        
        if delivery.status != 'pending':
            print(f"[TAKE DELIVERY] ERROR: Delivery {delivery_id} status is '{delivery.status}', expected 'pending'")
            error_response = {
                'error': 'Delivery not available',
                'detail': f'Delivery status is "{delivery.status}", but must be "pending" to be taken'
            }
            print(f"[TAKE DELIVERY] Returning 400 response: {error_response}")
            response = jsonify(error_response)
            response.headers['Content-Type'] = 'application/json; charset=utf-8'
            print(f"[TAKE DELIVERY] Response status: 400, Content-Type: {response.headers.get('Content-Type')}")
            print(f"[TAKE DELIVERY] Response data length: {len(response.data)} bytes")
            return response, 400
        
        # Try to find existing Driver record first
        # IMPORTANT: Check if driver profile already exists (created via /profile endpoint)
        driver = None
        user_service_url = app.config.get('USER_SERVICE_URL', 'http://localhost:3001')
        
        # FIRST: Try to find driver by user_id (most reliable - if profile was created via /profile endpoint)
        driver = Driver.query.filter_by(user_id=driver_id).first()
        print(f"[TAKE DELIVERY] Checked driver by user_id {driver_id}: {driver}")
        
        # SECOND: If not found, try to find by ID directly (fallback)
        if not driver:
            driver = Driver.query.get(driver_id)
            print(f"[TAKE DELIVERY] Checked driver by ID {driver_id}: {driver}")
        
        # THIRD: If not found, try to find by name matching user service
        if not driver:
            try:
                user_response = requests.get(
                    f"{user_service_url}/internal/users/{driver_id}", 
                    timeout=10
                )
                
                if user_response.status_code == 200:
                    user_data = user_response.json()
                    
                    # Try to find Driver by name matching user's full_name or username
                    driver = Driver.query.filter(
                        (Driver.name == user_data.get('full_name')) | 
                        (Driver.name == user_data.get('username'))
                    ).first()
                    print(f"[TAKE DELIVERY] Checked driver by name (from user service): {driver}")
                    
                    # FOURTH: If still not found, check all drivers to see if any has matching phone
                    # (in case user updated profile and phone matches)
                    if not driver:
                        user_phone = user_data.get('phone')
                        if user_phone and user_phone.strip():
                            driver = Driver.query.filter_by(phone=user_phone.strip()).first()
                            print(f"[TAKE DELIVERY] Checked driver by phone (from user service): {driver}")
                    
                    # FIFTH: If still not found, try to create new driver from user service data
                    if not driver:
                        # Check if user has phone number (required for driver)
                        user_phone = user_data.get('phone')
                        if not user_phone or user_phone.strip() == '':
                            print(f"[TAKE DELIVERY] ERROR: User {driver_id} does not have phone number. Driver profile setup required.")
                            error_response = {
                                'error': 'Driver profile incomplete',
                                'detail': 'Phone number is required to create driver profile. Please complete your driver profile setup first using the profile form.',
                                'requires_setup': True,
                                'missing_fields': ['phone']
                            }
                            print(f"[TAKE DELIVERY] Returning 400 response: {error_response}")
                            response = jsonify(error_response)
                            response.headers['Content-Type'] = 'application/json; charset=utf-8'
                            print(f"[TAKE DELIVERY] Response status: 400, Content-Type: {response.headers.get('Content-Type')}")
                            print(f"[TAKE DELIVERY] Response data length: {len(response.data)} bytes")
                            return response, 400
                        
                        # Create new Driver record for this user
                        driver = Driver(
                            user_id=driver_id,  # Link to User Service user_id
                            name=user_data.get('full_name') or user_data.get('username', 'Driver'),
                            phone=user_phone.strip(),  # Ensure it's not empty
                            vehicle_type=user_data.get('vehicle_type', 'motorcycle'),  # Default
                            vehicle_number=user_data.get('vehicle_number', ''),
                            is_available=True
                        )
                        db.session.add(driver)
                        try:
                            db.session.flush()  # Get the driver.id
                            print(f"[TAKE DELIVERY] Created new driver record: {driver.id} for user_id: {driver_id}")
                        except Exception as db_error:
                            db.session.rollback()
                            print(f"[TAKE DELIVERY] ERROR creating driver: {db_error}")
                            error_response = {
                                'error': 'Failed to create driver profile',
                                'detail': str(db_error)
                            }
                            response = jsonify(error_response)
                            response.headers['Content-Type'] = 'application/json; charset=utf-8'
                            return response, 400
                else:
                    print(f"[TAKE DELIVERY] User service returned status {user_response.status_code} for user_id {driver_id}")
                    
            except requests.exceptions.RequestException as e:
                print(f"[TAKE DELIVERY] Error connecting to User Service: {e}")
            except Exception as e:
                print(f"[TAKE DELIVERY] Error getting user info: {e}")
        
        if not driver:
            print(f"[TAKE DELIVERY] ERROR: Could not find or create driver for user_id {driver_id}")
            error_response = {
                'error': 'Driver not found',
                'detail': f'Could not find or create driver record for user_id: {driver_id}. Please ensure the user exists and has role "driver".'
            }
            print(f"[TAKE DELIVERY] Returning 404 response: {error_response}")
            response = jsonify(error_response)
            response.headers['Content-Type'] = 'application/json; charset=utf-8'
            print(f"[TAKE DELIVERY] Response status: 404, Content-Type: {response.headers.get('Content-Type')}")
            print(f"[TAKE DELIVERY] Response data length: {len(response.data)} bytes")
            return response, 404
        
        print(f"[TAKE DELIVERY] Driver found/created: driver_id={driver.id}, name={driver.name}, is_available={driver.is_available}")
        
        if not driver.is_available:
            print(f"[TAKE DELIVERY] ERROR: Driver {driver.id} is not available (is_available={driver.is_available})")
            error_response = {
                'error': 'Driver not available',
                'detail': f'Driver is currently not available. Please complete your current delivery first.'
            }
            print(f"[TAKE DELIVERY] Returning 400 response: {error_response}")
            response = jsonify(error_response)
            response.headers['Content-Type'] = 'application/json; charset=utf-8'
            print(f"[TAKE DELIVERY] Response status: 400, Content-Type: {response.headers.get('Content-Type')}")
            print(f"[TAKE DELIVERY] Response data length: {len(response.data)} bytes")
            return response, 400
        
        # Assign delivery to driver
        print(f"[TAKE DELIVERY] Assigning delivery {delivery_id} to driver {driver.id}")
        delivery.driver_id = driver.id
        delivery.status = 'assigned'
        driver.is_available = False
        
        db.session.commit()
        print(f"[TAKE DELIVERY] SUCCESS: Delivery {delivery_id} assigned to driver {driver.id}")
        
        # Notify Order Service (non-blocking)
        try:
            notify_order_service(delivery.order_id, 'assigned')
            print(f"[TAKE DELIVERY] Notified Order Service about order {delivery.order_id}")
        except Exception as e:
            print(f"[TAKE DELIVERY] WARNING: Failed to notify Order Service: {e}")
            # Don't fail the request if notification fails
        
        result = {
            'success': True,
            'message': 'Delivery assigned successfully',
            'delivery': delivery.to_dict()
        }
        print(f"[TAKE DELIVERY] SUCCESS - Returning response: {result}")
        response = jsonify(result)
        response.headers['Content-Type'] = 'application/json; charset=utf-8'
        print(f"[TAKE DELIVERY] Response status: 200, Content-Type: {response.headers.get('Content-Type')}")
        print(f"[TAKE DELIVERY] Response data length: {len(response.data)} bytes")
        return response, 200
        
    except Exception as e:
        import traceback
        db.session.rollback()
        print(f"\n[TAKE DELIVERY] {'='*60}", flush=True)
        print(f"[TAKE DELIVERY] EXCEPTION CAUGHT: {type(e).__name__}: {str(e)}", flush=True)
        print(f"[TAKE DELIVERY] Traceback:", flush=True)
        traceback.print_exc()
        sys.stdout.flush()
        
        error_response = {
            'error': 'Failed to assign delivery',
            'detail': str(e)
        }
        print(f"[TAKE DELIVERY] ERROR - Returning exception response: {error_response}", flush=True)
        sys.stdout.flush()
        
        try:
            response = jsonify(error_response)
            response.headers['Content-Type'] = 'application/json; charset=utf-8'
            print(f"[TAKE DELIVERY] Response status: 500, Content-Type: {response.headers.get('Content-Type')}", flush=True)
            print(f"[TAKE DELIVERY] Response data length: {len(response.data)} bytes", flush=True)
            print(f"[TAKE DELIVERY] {'='*60}\n", flush=True)
            sys.stdout.flush()
            return response, 500
        except Exception as json_error:
            print(f"[TAKE DELIVERY] ERROR creating JSON response: {json_error}", flush=True)
            traceback.print_exc()
            sys.stdout.flush()
            # Fallback: return simple text response
            from flask import Response
            return Response(
                f'{{"error": "Failed to assign delivery", "detail": "{str(e)}"}}',
                status=500,
                mimetype='application/json'
            ), 500

@app.route('/drivers/<int:driver_id>/profile', methods=['GET', 'PUT', 'OPTIONS'])
def driver_profile(driver_id):
    """Get or update driver profile
    Note: driver_id here is user_id from User Service
    """
    import sys
    import traceback
    
    # Handle OPTIONS request for CORS
    if request.method == 'OPTIONS':
        try:
            response = jsonify({})
            response.headers['Access-Control-Allow-Origin'] = '*'
            response.headers['Access-Control-Allow-Methods'] = 'GET, PUT, OPTIONS'
            response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
            return response
        except Exception as e:
            print(f"[DRIVER PROFILE] ERROR in OPTIONS handler: {e}", flush=True)
            traceback.print_exc()
            sys.stdout.flush()
            from flask import Response
            return Response('{}', status=200, mimetype='application/json')
    
    try:
        print(f"[DRIVER PROFILE] Request: {request.method} /drivers/{driver_id}/profile", flush=True)
        sys.stdout.flush()
        # Try to find driver by name matching user
        user_service_url = app.config.get('USER_SERVICE_URL', 'http://localhost:3001')
        driver = None
        
        # FIRST: Try to find driver by user_id (most reliable)
        driver = Driver.query.filter_by(user_id=driver_id).first()
        
        # SECOND: If not found, try to find by name matching user service
        if not driver:
            try:
                user_response = requests.get(
                    f"{user_service_url}/internal/users/{driver_id}", 
                    timeout=10
                )
                
                if user_response.status_code == 200:
                    user_data = user_response.json()
                    driver = Driver.query.filter(
                        (Driver.name == user_data.get('full_name')) | 
                        (Driver.name == user_data.get('username'))
                    ).first()
            except:
                pass
        
        # THIRD: Fallback: try to find by ID directly
        if not driver:
            driver = Driver.query.get(driver_id)
        
        if request.method == 'GET':
            if not driver:
                return jsonify({
                    'error': 'Driver profile not found',
                    'requires_setup': True
                }), 404
            
            return jsonify(driver.to_dict()), 200
        
        elif request.method == 'PUT':
            data = request.get_json()
            if not data:
                return jsonify({'error': 'Request body is required'}), 400
            
            # Validate required fields
            phone = data.get('phone', '').strip() if data.get('phone') else ''
            if not phone:
                return jsonify({
                    'error': 'Validation error',
                    'detail': 'Phone number is required'
                }), 400
            
            if driver:
                # Update existing driver
                driver.user_id = driver_id  # Ensure user_id is set
                driver.name = data.get('name', driver.name)
                driver.phone = phone
                driver.vehicle_type = data.get('vehicle_type', driver.vehicle_type or 'motorcycle')
                driver.vehicle_number = data.get('vehicle_number', driver.vehicle_number or '')
                driver.is_available = data.get('is_available', driver.is_available if driver.is_available is not None else True)
            else:
                # Create new driver
                driver = Driver(
                    user_id=driver_id,  # Link to User Service user_id
                    name=data.get('name', 'Driver'),
                    phone=phone,
                    vehicle_type=data.get('vehicle_type', 'motorcycle'),
                    vehicle_number=data.get('vehicle_number', ''),
                    is_available=data.get('is_available', True)
                )
                db.session.add(driver)
            
            try:
                db.session.commit()
                return jsonify(driver.to_dict()), 200
            except Exception as e:
                db.session.rollback()
                print(f"Error saving driver profile: {e}")
                return jsonify({
                    'error': 'Failed to save driver profile',
                    'detail': str(e)
                }), 400
                
    except Exception as e:
        db.session.rollback()
        print(f"Error in driver_profile: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': 'Internal server error',
            'detail': str(e)
        }), 500

@app.route('/drivers/<int:driver_id>/deliveries/<int:delivery_id>/update-status', methods=['PUT'])
def driver_update_delivery_status(driver_id, delivery_id):
    """Driver updates delivery status (picked_up, on_the_way, delivered)
    Note: driver_id here is user_id from User Service
    """
    try:
        delivery = Delivery.query.get(delivery_id)
        if not delivery:
            return jsonify({'error': 'Delivery not found'}), 404
        
        # Find Driver record for this user
        driver = None
        user_service_url = app.config.get('USER_SERVICE_URL', 'http://localhost:3001')
        
        # FIRST: Try to find by user_id (most reliable)
        try:
            driver = Driver.query.filter_by(user_id=driver_id).first()
        except Exception as e:
            print(f"[UPDATE STATUS] Error querying by user_id: {e}")
        
        # SECOND: Try to find by name matching
        if not driver:
            try:
                user_response = requests.get(
                    f"{user_service_url}/internal/users/{driver_id}", 
                    timeout=10
                )
                if user_response.status_code == 200:
                    user_data = user_response.json()
                    driver = Driver.query.filter(
                        (Driver.name == user_data.get('full_name')) | 
                        (Driver.name == user_data.get('username'))
                    ).first()
            except Exception as e:
                print(f"Error getting user info: {e}")
        
        # THIRD: Fallback: try to find by driver_id directly
        if not driver:
            driver = Driver.query.get(driver_id)
        
        if not driver:
            return jsonify({'error': 'Driver not found'}), 404
        
        if delivery.driver_id != driver.id:
            return jsonify({'error': 'This delivery is not assigned to you'}), 403
        
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Request body is required'}), 400
        
        new_status = data.get('status')
        
        if not new_status:
            return jsonify({'error': 'Status is required'}), 400
        
        if new_status not in ['picked_up', 'on_the_way', 'delivered']:
            return jsonify({'error': 'Invalid status. Must be: picked_up, on_the_way, or delivered'}), 400
        
        old_status = delivery.status
        delivery.status = new_status
        
        # If delivered, set actual delivery time and make driver available again
        if new_status == 'delivered':
            delivery.actual_delivery_time = datetime.utcnow()
            if delivery.driver:
                delivery.driver.is_available = True
        
        db.session.commit()
        
        # Notify Order Service (non-blocking)
        if old_status != new_status:
            try:
                notify_order_service(delivery.order_id, new_status)
            except Exception as e:
                print(f"Warning: Failed to notify Order Service: {e}")
        
        return jsonify({
            'success': True,
            'message': 'Delivery status updated successfully',
            'delivery': delivery.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"Error updating delivery status: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': 'Failed to update delivery status',
            'detail': str(e)
        }), 500

# Error handlers - Ensure all errors return JSON
@app.errorhandler(400)
def bad_request(error):
    """Handle 400 Bad Request errors"""
    return jsonify({
        'error': 'Bad request',
        'detail': str(error.description) if hasattr(error, 'description') else 'Invalid request'
    }), 400

@app.errorhandler(401)
def unauthorized(error):
    """Handle 401 Unauthorized errors"""
    return jsonify({
        'error': 'Unauthorized',
        'detail': 'Authentication required'
    }), 401

@app.errorhandler(403)
def forbidden(error):
    """Handle 403 Forbidden errors"""
    return jsonify({
        'error': 'Forbidden',
        'detail': 'Insufficient permissions'
    }), 403

@app.errorhandler(404)
def not_found(error):
    """Handle 404 Not Found errors"""
    return jsonify({
        'error': 'Not found',
        'detail': str(error.description) if hasattr(error, 'description') else 'Resource not found'
    }), 404

@app.errorhandler(405)
def method_not_allowed(error):
    """Handle 405 Method Not Allowed errors"""
    return jsonify({
        'error': 'Method not allowed',
        'detail': 'The method is not allowed for the requested URL'
    }), 405

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 Internal Server Error"""
    return jsonify({
        'error': 'Internal server error',
        'detail': 'An internal server error occurred'
    }), 500

@app.errorhandler(Exception)
def handle_exception(e):
    """Handle all other exceptions"""
    print(f"Unhandled exception: {str(e)}")
    import traceback
    traceback.print_exc()
    return jsonify({
        'error': 'Internal server error',
        'detail': str(e)
    }), 500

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
        # Check if user_id column exists, if not add it
        from sqlalchemy import inspect, text
        inspector = inspect(db.engine)
        columns = [col['name'] for col in inspector.get_columns('driver')]
        
        if 'user_id' not in columns:
            print("Adding user_id column to driver table...")
            try:
                # For SQLite, try to add column
                with db.engine.connect() as conn:
                    # SQLite supports ALTER TABLE ADD COLUMN
                    conn.execute(text("ALTER TABLE driver ADD COLUMN user_id INTEGER"))
                    conn.commit()
                print("✓ user_id column added successfully")
            except Exception as e:
                print(f"Warning: Could not add user_id column: {e}")
                print("You may need to recreate the database or migrate manually")
        
        db.create_all()
        
        # Create sample drivers if database is empty
        if Driver.query.count() == 0:
            driver1 = Driver(
                name='Budi Santoso',
                phone='081234567890',
                vehicle_type='motorcycle',
                vehicle_number='B 1234 XYZ',
                is_available=True,
                current_latitude=-6.2088,
                current_longitude=106.8456
            )
            
            driver2 = Driver(
                name='Siti Nurhaliza',
                phone='081234567891',
                vehicle_type='motorcycle',
                vehicle_number='B 5678 ABC',
                is_available=True,
                current_latitude=-6.2146,
                current_longitude=106.8451
            )
            
            db.session.add_all([driver1, driver2])
            db.session.commit()
            print("Sample drivers created")
    
    port = app.config['PORT']
    print(f"Delivery Service running on http://localhost:{port}")
    print(f"Swagger docs: http://localhost:{port}/api-docs")
    app.run(host='0.0.0.0', port=port, debug=True)

