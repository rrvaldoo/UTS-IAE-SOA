from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_restx import Api, Resource, fields
from models import db, User
from config import Config
import os
import jwt
from datetime import datetime, timedelta

app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
CORS(app)

# Initialize API documentation
api = Api(app, doc='/api-docs/', version='1.0',
          title='User Service API',
          description='API documentation for User Service - Authentication and User Management')

# Define data models for documentation
user_model = api.model('User', {
    'id': fields.Integer(description='User ID'),
    'username': fields.String(description='Username'),
    'email': fields.String(description='User email'),
    'full_name': fields.String(description='Full name'),
    'phone': fields.String(description='Phone number'),
    'address': fields.String(description='Address'),
    'role': fields.String(description='User role (user, admin, driver)'),
    'created_at': fields.DateTime(description='Creation timestamp')
})

user_input = api.model('UserInput', {
    'username': fields.String(required=True, description='Username'),
    'email': fields.String(required=True, description='User email'),
    'password': fields.String(required=True, description='User password'),
    'full_name': fields.String(description='Full name'),
    'phone': fields.String(description='Phone number'),
    'address': fields.String(description='Address')
})

login_input = api.model('LoginInput', {
    'username': fields.String(required=True, description='Username or email'),
    'password': fields.String(required=True, description='Password')
})

# Define namespaces
auth_ns = api.namespace('auth', description='Authentication operations')
users_ns = api.namespace('users', description='User operations')

def generate_token(user):
    """Generate JWT token for user"""
    payload = {
        'user_id': user.id,
        'username': user.username,
        'email': user.email,
        'role': user.role,  # Include role in token
        'exp': datetime.utcnow() + timedelta(days=1)
    }
    return jwt.encode(payload, app.config['JWT_SECRET'], algorithm='HS256')

def get_current_user():
    """Get current user from JWT token"""
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return None
    
    token = auth_header.split(' ')[1]
    try:
        decoded = jwt.decode(token, app.config['JWT_SECRET'], algorithms=['HS256'])
        user_id = decoded.get('user_id')
        if user_id:
            return User.query.get(user_id)
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None
    return None

def require_auth():
    """Decorator to require authentication"""
    def decorator(f):
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if not user:
                return {'error': 'Authentication required'}, 401
            request.current_user = user
            return f(*args, **kwargs)
        wrapper.__name__ = f.__name__
        return wrapper
    return decorator

def require_role(allowed_roles):
    """Decorator to require specific roles"""
    def decorator(f):
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if not user:
                return {'error': 'Authentication required'}, 401
            if user.role not in allowed_roles:
                return {'error': 'Insufficient permissions'}, 403
            request.current_user = user
            return f(*args, **kwargs)
        wrapper.__name__ = f.__name__
        return wrapper
    return decorator

@auth_ns.route('/register')
class Register(Resource):
    @auth_ns.doc('register_user')
    @auth_ns.expect(user_input)
    def post(self):
        """Register a new user"""
        try:
            data = request.get_json()
            
            # Validate request body exists
            if not data:
                return {'error': 'Request body is required'}, 400
            
            # Validate required fields
            username = data.get('username', '').strip()
            email = data.get('email', '').strip()
            password = data.get('password', '')
            
            if not username:
                return {'error': 'Username is required'}, 400
            if not email:
                return {'error': 'Email is required'}, 400
            if not password:
                return {'error': 'Password is required'}, 400
            
            # Validate email format
            if '@' not in email or '.' not in email.split('@')[1]:
                return {'error': 'Invalid email format'}, 400
            
            # Validate password length
            if len(password) < 6:
                return {'error': 'Password must be at least 6 characters'}, 400
            
            # Check if user already exists
            if User.query.filter_by(username=username).first():
                return {'error': 'Username already exists'}, 400
            
            if User.query.filter_by(email=email).first():
                return {'error': 'Email already exists'}, 400
            
            # Create new user with role='user' by default
            user = User(
                username=username,
                email=email,
                full_name=data.get('full_name', '').strip() if data.get('full_name') else None,
                phone=data.get('phone', '').strip() if data.get('phone') else None,
                address=data.get('address', '').strip() if data.get('address') else None,
                role='user'  # Default role for registration
            )
            user.set_password(password)
            
            db.session.add(user)
            db.session.commit()
            
            token = generate_token(user)
            
            return {
                'success': True,
                'token': token,
                'user': user.to_dict()
            }, 201
        except Exception as e:
            db.session.rollback()
            print(f"Registration error: {str(e)}")
            return {'error': f'Registration failed: {str(e)}'}, 500

@auth_ns.route('/login')
class Login(Resource):
    @auth_ns.doc('login_user')
    @auth_ns.expect(login_input)
    def post(self):
        """Login user"""
        data = request.get_json()
        
        if not data.get('username') or not data.get('password'):
            return {'error': 'Username and password are required'}, 400
        
        # Find user by username or email
        user = User.query.filter(
            (User.username == data['username']) | (User.email == data['username'])
        ).first()
        
        if not user or not user.check_password(data['password']):
            return {'error': 'Invalid credentials'}, 401
        
        token = generate_token(user)
        
        return {
            'success': True,
            'token': token,
            'user': user.to_dict()
        }, 200

@users_ns.route('/')
class UserList(Resource):
    @users_ns.doc('list_users')
    @users_ns.marshal_list_with(user_model)
    def get(self):
        """Get all users (admin only) or filtered by role"""
        # Check authentication
        user = get_current_user()
        if not user:
            return {'error': 'Authentication required'}, 401
        
        # Get query parameters
        role_filter = request.args.get('role')
        
        # Admin can see all users or filter by role
        if user.role == 'admin':
            if role_filter:
                users = User.query.filter_by(role=role_filter).all()
            else:
                users = User.query.all()
        # Non-admin can only see users with same role or their own profile
        else:
            if role_filter == user.role:
                users = User.query.filter_by(role=role_filter).all()
            else:
                users = [user]  # Only themselves
        
        return [u.to_dict() for u in users], 200
    
    @users_ns.doc('create_user')
    @users_ns.expect(user_input)
    @users_ns.marshal_with(user_model, code=201)
    def post(self):
        """Create a new user (admin only)"""
        # Check authentication
        current_user = get_current_user()
        if not current_user:
            return {'error': 'Authentication required'}, 401
        
        # Only admin can create users
        if current_user.role != 'admin':
            return {'error': 'Only admin can create users'}, 403
        
        try:
            data = request.get_json()
            if not data:
                return {'error': 'Request body is required'}, 400
            
            # Validate required fields
            username = data.get('username', '').strip()
            email = data.get('email', '').strip()
            password = data.get('password', '')
            role = data.get('role', 'user').strip().lower()
            
            if not username:
                return {'error': 'Username is required'}, 400
            if not email:
                return {'error': 'Email is required'}, 400
            if not password:
                return {'error': 'Password is required'}, 400
            
            # Validate role
            if role not in ['user', 'admin', 'driver']:
                return {'error': 'Invalid role. Must be user, admin, or driver'}, 400
            
            # Validate email format
            if '@' not in email or '.' not in email.split('@')[1]:
                return {'error': 'Invalid email format'}, 400
            
            # Validate password length
            if len(password) < 6:
                return {'error': 'Password must be at least 6 characters'}, 400
            
            # Check if user already exists
            if User.query.filter_by(username=username).first():
                return {'error': 'Username already exists'}, 400
            
            if User.query.filter_by(email=email).first():
                return {'error': 'Email already exists'}, 400
            
            # Create new user
            user = User(
                username=username,
                email=email,
                full_name=data.get('full_name', '').strip() if data.get('full_name') else None,
                phone=data.get('phone', '').strip() if data.get('phone') else None,
                address=data.get('address', '').strip() if data.get('address') else None,
                role=role
            )
            user.set_password(password)
            
            db.session.add(user)
            db.session.commit()
            
            return user.to_dict(), 201
        except Exception as e:
            db.session.rollback()
            print(f"Create user error: {str(e)}")
            return {'error': f'Create user failed: {str(e)}'}, 500

@users_ns.route('/<int:id>')
@users_ns.response(404, 'User not found')
@users_ns.param('id', 'The user identifier')
class UserResource(Resource):
    @users_ns.doc('get_user')
    @users_ns.marshal_with(user_model)
    def get(self, id):
        """Get user by ID"""
        # Check authentication
        current_user = get_current_user()
        if not current_user:
            return {'error': 'Authentication required'}, 401
        
        user = User.query.get(id)
        if not user:
            return {'error': 'User not found'}, 404
        
        # Users can only view their own profile unless admin
        if current_user.role != 'admin' and current_user.id != id:
            return {'error': 'You can only view your own profile'}, 403
        
        return user.to_dict(), 200
    
    @users_ns.doc('update_user')
    @users_ns.expect(user_input)
    @users_ns.marshal_with(user_model)
    def put(self, id):
        """Update user by ID"""
        # Check authentication
        current_user = get_current_user()
        if not current_user:
            return {'error': 'Authentication required'}, 401
        
        user = User.query.get(id)
        if not user:
            return {'error': 'User not found'}, 404
        
        # Users can only update their own profile unless admin
        if current_user.role != 'admin' and current_user.id != id:
            return {'error': 'You can only update your own profile'}, 403
        
        data = request.get_json()
        if not data:
            return {'error': 'Request body is required'}, 400
        
        try:
            # Admin can update role, regular users cannot
            if 'role' in data:
                if current_user.role != 'admin':
                    return {'error': 'Only admin can change user roles'}, 403
                if data['role'] not in ['user', 'admin', 'driver']:
                    return {'error': 'Invalid role. Must be user, admin, or driver'}, 400
                user.role = data['role']
            
            if 'email' in data and data['email']:
                email = data['email'].strip()
                if email != user.email:
                    if User.query.filter_by(email=email).first():
                        return {'error': 'Email already exists'}, 400
                    user.email = email
            
            if 'username' in data and data['username']:
                username = data['username'].strip()
                if username != user.username:
                    if User.query.filter_by(username=username).first():
                        return {'error': 'Username already exists'}, 400
                    user.username = username
            
            if 'password' in data and data['password']:
                if len(data['password']) < 6:
                    return {'error': 'Password must be at least 6 characters'}, 400
                user.set_password(data['password'])
            
            if 'full_name' in data:
                user.full_name = data['full_name'].strip() if data.get('full_name') else None
            if 'phone' in data:
                user.phone = data['phone'].strip() if data.get('phone') else None
            if 'address' in data:
                user.address = data['address'].strip() if data.get('address') else None
            
            user.updated_at = datetime.utcnow()
            db.session.commit()
            
            return user.to_dict(), 200
        except Exception as e:
            db.session.rollback()
            print(f"Update error: {str(e)}")
            return {'error': f'Update failed: {str(e)}'}, 500
    
    @users_ns.doc('delete_user')
    @users_ns.response(204, 'User deleted')
    def delete(self, id):
        """Delete user by ID (admin only)"""
        # Check authentication
        current_user = get_current_user()
        if not current_user:
            return {'error': 'Authentication required'}, 401
        
        # Only admin can delete users
        if current_user.role != 'admin':
            return {'error': 'Only admin can delete users'}, 403
        
        user = User.query.get(id)
        if not user:
            return {'error': 'User not found'}, 404
        
        # Prevent deleting yourself
        if current_user.id == id:
            return {'error': 'Cannot delete your own account'}, 400
        
        try:
            db.session.delete(user)
            db.session.commit()
            return '', 204
        except Exception as e:
            db.session.rollback()
            print(f"Delete error: {str(e)}")
            return {'error': f'Delete failed: {str(e)}'}, 500

# Profile endpoint for current user
@users_ns.route('/profile')
class UserProfile(Resource):
    @users_ns.doc('get_profile')
    @users_ns.marshal_with(user_model)
    def get(self):
        """Get current user profile"""
        current_user = get_current_user()
        if not current_user:
            return {'error': 'Authentication required'}, 401
        return current_user.to_dict(), 200
    
    @users_ns.doc('update_profile')
    @users_ns.expect(user_input)
    @users_ns.marshal_with(user_model)
    def put(self):
        """Update current user profile"""
        current_user = get_current_user()
        if not current_user:
            return {'error': 'Authentication required'}, 401
        
        data = request.get_json()
        if not data:
            return {'error': 'Request body is required'}, 400
        
        try:
            # Users cannot change their own role
            if 'role' in data:
                return {'error': 'Cannot change your own role'}, 403
            
            if 'email' in data and data['email']:
                email = data['email'].strip()
                if email != current_user.email:
                    if User.query.filter_by(email=email).first():
                        return {'error': 'Email already exists'}, 400
                    current_user.email = email
            
            if 'username' in data and data['username']:
                username = data['username'].strip()
                if username != current_user.username:
                    if User.query.filter_by(username=username).first():
                        return {'error': 'Username already exists'}, 400
                    current_user.username = username
            
            if 'password' in data and data['password']:
                if len(data['password']) < 6:
                    return {'error': 'Password must be at least 6 characters'}, 400
                current_user.set_password(data['password'])
            
            if 'full_name' in data:
                current_user.full_name = data['full_name'].strip() if data.get('full_name') else None
            if 'phone' in data:
                current_user.phone = data['phone'].strip() if data.get('phone') else None
            if 'address' in data:
                current_user.address = data['address'].strip() if data.get('address') else None
            
            current_user.updated_at = datetime.utcnow()
            db.session.commit()
            
            return current_user.to_dict(), 200
        except Exception as e:
            db.session.rollback()
            print(f"Update profile error: {str(e)}")
            return {'error': f'Update profile failed: {str(e)}'}, 500

# Internal endpoints for service communication
@app.route('/internal/users/<int:user_id>', methods=['GET'])
def get_user_internal(user_id):
    """Internal endpoint for other services"""
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    return jsonify(user.to_dict()), 200

@app.route('/internal/users/validate', methods=['POST'])
def validate_user_internal():
    """Internal endpoint to validate user"""
    data = request.get_json()
    user_id = data.get('user_id')
    
    if not user_id:
        return jsonify({'error': 'user_id is required'}), 400
    
    user = User.query.get(user_id)
    if not user:
        return jsonify({'valid': False, 'error': 'User not found'}), 404
    
    return jsonify({'valid': True, 'user': user.to_dict()}), 200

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
        
        # Create default admin user if not exists
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                email='admin@fooddelivery.com',
                full_name='Administrator',
                role='admin'
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print("Default admin user created: admin/admin123")
        
        # Create default driver user if not exists
        if not User.query.filter_by(username='driver').first():
            driver = User(
                username='driver',
                email='driver@fooddelivery.com',
                full_name='Driver Test',
                role='driver'
            )
            driver.set_password('driver123')
            db.session.add(driver)
            db.session.commit()
            print("Default driver user created: driver/driver123")
    
    port = app.config['PORT']
    print(f"User Service running on http://localhost:{port}")
    print(f"Swagger docs: http://localhost:{port}/api-docs")
    app.run(host='0.0.0.0', port=port, debug=True)

