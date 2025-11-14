from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix
import requests
from config import Config
from datetime import datetime
import jwt

app = Flask(__name__)
app.config.from_object(Config)
CORS(app)
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Don't parse JSON for GET requests
@app.before_request
def handle_preflight():
    if request.method == 'GET':
        # Don't try to parse JSON body for GET requests
        pass

# Service URLs mapping
SERVICES = {
    'user-service': Config.USER_SERVICE_URL,
    'restaurant-service': Config.RESTAURANT_SERVICE_URL,
    'order-service': Config.ORDER_SERVICE_URL,
    'payment-service': Config.PAYMENT_SERVICE_URL,
    'delivery-service': Config.DELIVERY_SERVICE_URL
}

def verify_token(token):
    """Verify JWT token"""
    try:
        decoded = jwt.decode(token, app.config['JWT_SECRET'], algorithms=['HS256'])
        print(f"[GATEWAY] Token verified: user_id={decoded.get('user_id')}, role={decoded.get('role')}, username={decoded.get('username')}")
        return decoded
    except jwt.ExpiredSignatureError:
        print(f"[GATEWAY] Token expired")
        return None
    except jwt.InvalidTokenError as e:
        print(f"[GATEWAY] Invalid token: {str(e)}")
        return None
    except Exception as e:
        print(f"[GATEWAY] Error verifying token: {str(e)}")
        return None

def require_role(allowed_roles):
    """Decorator to require specific roles"""
    def decorator(f):
        def wrapper(*args, **kwargs):
            auth_header = request.headers.get('Authorization')
            if not auth_header or not auth_header.startswith('Bearer '):
                return jsonify({'error': 'Authentication required'}), 401
            
            token = auth_header.split(' ')[1]
            user = verify_token(token)
            if not user:
                return jsonify({'error': 'Invalid or expired token'}), 401
            
            user_role = user.get('role', 'user')
            if user_role not in allowed_roles:
                return jsonify({'error': 'Insufficient permissions'}), 403
            
            # Attach user info to request for use in route handlers
            request.current_user = user
            return f(*args, **kwargs)
        wrapper.__name__ = f.__name__
        return wrapper
    return decorator

def proxy_request(service_name, path, method='GET', data=None, headers=None):
    """Proxy request to service"""
    if service_name not in SERVICES:
        return {'error': f'Service {service_name} not found'}, 404
    
    service_url = SERVICES[service_name]
    url = f"{service_url}{path}"
    
    try:
        if method == 'GET':
            response = requests.get(url, headers=headers, timeout=30)
        elif method == 'POST':
            response = requests.post(url, json=data, headers=headers, timeout=30)
        elif method == 'PUT':
            response = requests.put(url, json=data, headers=headers, timeout=30)
        elif method == 'DELETE':
            response = requests.delete(url, headers=headers, timeout=30)
        else:
            return {'error': 'Method not allowed'}, 405
        
        # Try to parse JSON, but handle non-JSON responses
        try:
            # Check content type first
            content_type = response.headers.get('Content-Type', '')
            print(f"[GATEWAY] Response from {service_name}: status={response.status_code}, content-type={content_type}")
            print(f"[GATEWAY] Response headers: {dict(response.headers)}")
            
            # Try to get response text first for debugging
            response_text = response.text if hasattr(response, 'text') else ''
            response_text_length = len(response_text) if response_text else 0
            print(f"[GATEWAY] Response text length: {response_text_length} bytes")
            
            if response_text:
                print(f"[GATEWAY] Response text preview (first 500 chars): {response_text[:500]}")
            else:
                print(f"[GATEWAY] WARNING: Response text is empty!")
            
            # Try to parse as JSON
            if response_text and response_text.strip():
                # Try to parse as JSON first
                try:
                    if 'application/json' in content_type or response_text.strip().startswith(('{', '[')):
                        response_data = response.json()
                        print(f"[GATEWAY] Successfully parsed JSON response: {response_data}")
                        return response_data, response.status_code
                    else:
                        # Response has text but not JSON format
                        print(f"[GATEWAY] WARNING: Non-JSON response from {service_name}")
                        return {
                            'error': 'Invalid response from service',
                            'detail': f'Service returned non-JSON response: {response_text[:200]}',
                            'status_code': response.status_code
                        }, response.status_code
                except ValueError as json_error:
                    # JSON parse error
                    print(f"[GATEWAY] JSON parse error: {json_error}")
                    print(f"[GATEWAY] Response text was: {response_text[:500]}")
                    return {
                        'error': 'Failed to parse service response',
                        'detail': f'Service returned invalid JSON: {str(json_error)}. Response: {response_text[:200]}',
                        'status_code': response.status_code
                    }, response.status_code
            else:
                # Empty response - return error with status code
                print(f"[GATEWAY] WARNING: Empty response from {service_name} with status {response.status_code}")
                # Even if empty, create a proper error response
                error_detail = f'Service returned empty response with status {response.status_code}'
                if response.status_code == 400:
                    error_detail += '. Check delivery service logs for details.'
                elif response.status_code == 404:
                    error_detail += '. Endpoint may not exist or delivery not found.'
                elif response.status_code == 500:
                    error_detail += '. Internal server error in delivery service.'
                return {
                    'error': 'Empty response from service',
                    'detail': error_detail,
                    'status_code': response.status_code
                }, response.status_code
                
        except (ValueError, requests.exceptions.JSONDecodeError) as e:
            # JSON decode error
            print(f"[GATEWAY] JSON decode error from {service_name}: {str(e)}")
            error_msg = 'Unknown error'
            try:
                response_text = response.text[:500] if hasattr(response, 'text') and response.text else 'Invalid response'
                if response_text:
                    error_msg = f'Failed to decode JSON: {response_text[:200]}'
                else:
                    error_msg = f'Empty response with status {response.status_code}'
            except:
                error_msg = f'Invalid response with status {response.status_code}'
            
            # Always return JSON error response
            return {
                'error': 'Failed to parse service response',
                'detail': error_msg,
                'status_code': response.status_code
            }, response.status_code
    except requests.exceptions.ConnectionError as e:
        print(f"Connection error to {service_name} at {service_url}: {e}")
        return {'error': f'Cannot connect to {service_name}. Please ensure the service is running on {service_url}'}, 503
    except requests.exceptions.Timeout as e:
        print(f"Timeout error to {service_name}: {e}")
        return {'error': f'Request to {service_name} timed out'}, 504
    except requests.exceptions.RequestException as e:
        print(f"Error proxying to {service_name}: {e}")
        return {'error': f'Service {service_name} unavailable: {str(e)}'}, 503

# Health check endpoint
@app.route('/health', methods=['GET'])
def health_check():
    """Health check for API Gateway"""
    services_status = {}
    
    for service_name, service_url in SERVICES.items():
        try:
            response = requests.get(f"{service_url}/health", timeout=5)
            services_status[service_name] = {
                'status': 'healthy' if response.status_code == 200 else 'unhealthy',
                'url': service_url
            }
        except:
            services_status[service_name] = {
                'status': 'unavailable',
                'url': service_url
            }
    
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'gateway': 'API Gateway',
        'services': services_status
    }), 200

# User Service routes
@app.route('/api/user-service/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE'])
def user_service_proxy(path):
    """Proxy requests to User Service"""
    # Check authentication for protected routes (except /auth/*)
    if not path.startswith('auth/'):
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        user = verify_token(token)
        if not user:
            return jsonify({'error': 'Invalid or expired token'}), 401
    
    # Only parse JSON for POST/PUT requests
    data = None
    if request.method in ['POST', 'PUT']:
        data = request.get_json() if request.is_json else None
    
    headers = dict(request.headers)
    headers.pop('Host', None)
    headers.pop('Content-Length', None)
    
    result, status_code = proxy_request('user-service', f'/{path}', request.method, data, headers)
    response = jsonify(result)
    response.status_code = status_code
    return response

# Restaurant Service routes
@app.route('/api/restaurant-service/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE'])
def restaurant_service_proxy(path):
    """Proxy requests to Restaurant Service"""
    # Only parse JSON for POST/PUT requests
    data = None
    if request.method in ['POST', 'PUT']:
        data = request.get_json() if request.is_json else None
    
    headers = dict(request.headers)
    headers.pop('Host', None)
    headers.pop('Content-Length', None)
    
    result, status_code = proxy_request('restaurant-service', f'/{path}', request.method, data, headers)
    response = jsonify(result)
    response.status_code = status_code
    return response

# Order Service routes
@app.route('/api/order-service/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE'])
def order_service_proxy(path):
    """Proxy requests to Order Service"""
    # Check authentication
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return jsonify({'error': 'Authentication required'}), 401
    
    token = auth_header.split(' ')[1]
    user = verify_token(token)
    if not user:
        return jsonify({'error': 'Invalid or expired token'}), 401
    
    # Check role for admin endpoints
    if path.startswith('admin/'):
        user_role = user.get('role', 'user')
        if user_role != 'admin':
            return jsonify({'error': 'Admin access required'}), 403
    
    # Only parse JSON for POST/PUT requests
    data = None
    if request.method in ['POST', 'PUT']:
        data = request.get_json() if request.is_json else None
    
    headers = dict(request.headers)
    headers.pop('Host', None)
    headers.pop('Content-Length', None)
    
    result, status_code = proxy_request('order-service', f'/{path}', request.method, data, headers)
    response = jsonify(result)
    response.status_code = status_code
    return response

# Payment Service routes
@app.route('/api/payment-service/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE'])
def payment_service_proxy(path):
    """Proxy requests to Payment Service"""
    # Check authentication
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return jsonify({'error': 'Authentication required'}), 401
    
    token = auth_header.split(' ')[1]
    user = verify_token(token)
    if not user:
        return jsonify({'error': 'Invalid or expired token'}), 401
    
    # Only parse JSON for POST/PUT requests
    data = None
    if request.method in ['POST', 'PUT']:
        data = request.get_json() if request.is_json else None
    
    headers = dict(request.headers)
    headers.pop('Host', None)
    headers.pop('Content-Length', None)
    
    result, status_code = proxy_request('payment-service', f'/{path}', request.method, data, headers)
    response = jsonify(result)
    response.status_code = status_code
    return response

# Delivery Service routes
@app.route('/api/delivery-service/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE'])
def delivery_service_proxy(path):
    """Proxy requests to Delivery Service"""
    # Check authentication
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return jsonify({'error': 'Authentication required'}), 401
    
    token = auth_header.split(' ')[1]
    user = verify_token(token)
    if not user:
        return jsonify({'error': 'Invalid or expired token'}), 401
    
    user_role = user.get('role', 'user')
    user_id = user.get('user_id')
    
    print(f"[GATEWAY] User authenticated: user_id={user_id}, role={user_role}, path={path}")
    
    # Check role for driver endpoints
    if path.startswith('drivers/'):
        # Extract driver_id from path (e.g., /drivers/1/deliveries)
        path_parts = path.split('/')
        if len(path_parts) >= 2 and path_parts[0] == 'drivers':
            try:
                path_driver_id = int(path_parts[1])
                print(f"[GATEWAY] Driver endpoint check: user_id={user_id}, path_driver_id={path_driver_id}, role={user_role}")
                
                # Driver can only access their own endpoints
                if user_role == 'driver' and path_driver_id != user_id:
                    print(f"[GATEWAY] ERROR: Driver {user_id} tried to access driver {path_driver_id} endpoint: {path}")
                    return jsonify({
                        'error': 'Access denied',
                        'detail': f'You can only access your own deliveries. Your user_id is {user_id}, but requested driver_id is {path_driver_id}'
                    }), 403
                # Admin can access any driver's endpoints
                elif user_role != 'admin' and user_role != 'driver':
                    print(f"[GATEWAY] ERROR: User {user_id} with role {user_role} tried to access driver endpoint: {path}")
                    return jsonify({
                        'error': 'Access denied',
                        'detail': 'Driver or admin access required'
                    }), 403
                else:
                    print(f"[GATEWAY] Access granted: {user_role} accessing driver {path_driver_id}")
            except ValueError as e:
                print(f"[GATEWAY] WARNING: Could not parse driver_id from path: {path_parts}, error: {e}")
                pass  # If driver_id is not a number, let it pass through
    
    # Only parse JSON for POST/PUT requests
    data = None
    if request.method in ['POST', 'PUT']:
        try:
            data = request.get_json() if request.is_json else None
            print(f"[GATEWAY] Parsed request data for {request.method}: {data}")
        except Exception as e:
            print(f"[GATEWAY] ERROR parsing JSON for {request.method}: {e}")
            data = None
    
    headers = dict(request.headers)
    headers.pop('Host', None)
    headers.pop('Content-Length', None)
    
    # Ensure Authorization header is passed through
    if 'Authorization' not in headers and auth_header:
        headers['Authorization'] = auth_header
        print(f"[GATEWAY] Added Authorization header to request")
    
    # CRITICAL LOG - Pastikan ini selalu muncul
    print(f"\n[GATEWAY] {'='*60}")
    print(f"[GATEWAY] PROXYING REQUEST: {request.method} /api/delivery-service/{path}")
    print(f"[GATEWAY] Full URL will be: http://localhost:3005/{path}")
    print(f"[GATEWAY] Headers: {list(headers.keys())}")
    if data:
        print(f"[GATEWAY] Request body: {data}")
    else:
        print(f"[GATEWAY] No request body (data=None)")
    print(f"[GATEWAY] {'='*60}\n")
    
    try:
        result, status_code = proxy_request('delivery-service', f'/{path}', request.method, data, headers)
        
        # Log ALL responses for debugging
        print(f"[GATEWAY] {'='*60}")
        print(f"[GATEWAY] RESPONSE RECEIVED: status={status_code}")
        print(f"[GATEWAY] Result type: {type(result)}")
        print(f"[GATEWAY] Result: {result}")
        print(f"[GATEWAY] {'='*60}\n")
        
        if status_code >= 400:
            print(f"[GATEWAY] ERROR RESPONSE: status_code={status_code}, result={result}")
    except Exception as e:
        print(f"[GATEWAY] EXCEPTION in proxy_request: {e}")
        import traceback
        traceback.print_exc()
        result = {
            'error': 'Gateway error',
            'detail': str(e)
        }
        status_code = 500
    
    response = jsonify(result)
    response.status_code = status_code
    return response

# Auth routes (forward to user service)
@app.route('/api/auth/<path:path>', methods=['POST'])
def auth_proxy(path):
    """Proxy authentication requests to User Service"""
    data = request.get_json() if request.is_json else None
    headers = dict(request.headers)
    headers.pop('Host', None)
    headers.pop('Content-Length', None)
    
    result, status_code = proxy_request('user-service', f'/auth/{path}', request.method, data, headers)
    response = jsonify(result)
    response.status_code = status_code
    return response

# Error handlers - Ensure all errors return JSON
@app.errorhandler(400)
def bad_request(error):
    return jsonify({
        'error': 'Bad request',
        'detail': str(error.description) if hasattr(error, 'description') else 'Invalid request'
    }), 400

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'error': 'Endpoint not found',
        'detail': 'The requested endpoint does not exist'
    }), 404

@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({
        'error': 'Method not allowed',
        'detail': 'The HTTP method is not allowed for this endpoint'
    }), 405

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'error': 'Internal server error',
        'detail': 'An internal server error occurred'
    }), 500

@app.errorhandler(Exception)
def handle_exception(e):
    """Handle all other exceptions"""
    print(f"Unhandled exception in API Gateway: {str(e)}")
    import traceback
    traceback.print_exc()
    return jsonify({
        'error': 'Internal server error',
        'detail': str(e)
    }), 500

if __name__ == '__main__':
    port = app.config['PORT']
    print(f"API Gateway running on http://localhost:{port}")
    print(f"Health check: http://localhost:{port}/health")
    print("\nAvailable routes:")
    print("  - /api/user-service/*")
    print("  - /api/restaurant-service/*")
    print("  - /api/order-service/*")
    print("  - /api/payment-service/*")
    print("  - /api/delivery-service/*")
    print("  - /api/auth/*")
    app.run(host='0.0.0.0', port=port, debug=True)

