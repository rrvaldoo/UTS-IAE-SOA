from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_restx import Api, Resource, fields
from models import db, Bill, Transaction
from config import Config
from datetime import datetime
import requests
import uuid

app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
CORS(app)

# Initialize API documentation
api = Api(app, doc='/api-docs/', version='1.0',
          title='Payment Service API',
          description='API documentation for Payment Service - Payment and Transaction Management')

# Define data models for documentation
bill_model = api.model('Bill', {
    'id': fields.Integer(description='Bill ID'),
    'order_id': fields.Integer(description='Order ID'),
    'user_id': fields.Integer(description='User ID'),
    'amount': fields.Float(description='Amount'),
    'status': fields.String(description='Status'),
    'payment_method': fields.String(description='Payment method'),
    'payment_date': fields.DateTime(description='Payment date'),
    'created_at': fields.DateTime(description='Creation timestamp')
})

bill_input = api.model('BillInput', {
    'order_id': fields.Integer(required=True, description='Order ID'),
    'user_id': fields.Integer(required=True, description='User ID'),
    'amount': fields.Float(required=True, description='Amount'),
    'payment_method': fields.String(description='Payment method')
})

transaction_model = api.model('Transaction', {
    'id': fields.Integer(description='Transaction ID'),
    'bill_id': fields.Integer(description='Bill ID'),
    'transaction_ref': fields.String(description='Transaction reference'),
    'amount': fields.Float(description='Amount'),
    'status': fields.String(description='Status'),
    'payment_method': fields.String(description='Payment method'),
    'transaction_date': fields.DateTime(description='Transaction date'),
    'notes': fields.String(description='Notes')
})

# Define namespaces
bills_ns = api.namespace('bills', description='Bill operations')
payments_ns = api.namespace('payments', description='Payment operations')
transactions_ns = api.namespace('transactions', description='Transaction operations')

def notify_order_service(order_id, status):
    """Notify Order Service about payment status update"""
    try:
        url = f"{app.config['ORDER_SERVICE_URL']}/internal/orders/{order_id}/payment-status"
        response = requests.put(url, json={'status': status}, timeout=5)
        return response.status_code == 200
    except Exception as e:
        print(f"Failed to notify Order Service: {e}")
        return False

@bills_ns.route('/')
class BillList(Resource):
    @bills_ns.doc('list_bills')
    @bills_ns.param('user_id', 'Filter by user ID')
    @bills_ns.param('order_id', 'Filter by order ID')
    @bills_ns.marshal_list_with(bill_model)
    def get(self):
        """Get all bills"""
        user_id = request.args.get('user_id', type=int)
        order_id = request.args.get('order_id', type=int)
        
        query = Bill.query
        
        if user_id:
            query = query.filter_by(user_id=user_id)
        if order_id:
            query = query.filter_by(order_id=order_id)
        
        bills = query.all()
        return [bill.to_dict() for bill in bills], 200
    
    @bills_ns.doc('create_bill')
    @bills_ns.expect(bill_input)
    @bills_ns.marshal_with(bill_model, code=201)
    def post(self):
        """Create a new bill"""
        data = request.get_json()
        
        if not data.get('order_id') or not data.get('user_id') or not data.get('amount'):
            return {'error': 'order_id, user_id, and amount are required'}, 400
        
        # Check if bill already exists for this order
        existing_bill = Bill.query.filter_by(order_id=data['order_id']).first()
        if existing_bill:
            return {'error': 'Bill already exists for this order'}, 400
        
        bill = Bill(
            order_id=data['order_id'],
            user_id=data['user_id'],
            amount=data['amount'],
            payment_method=data.get('payment_method', 'cash'),
            status='pending'
        )
        
        db.session.add(bill)
        db.session.commit()
        
        return bill.to_dict(), 201

@bills_ns.route('/<int:id>')
@bills_ns.response(404, 'Bill not found')
@bills_ns.param('id', 'The bill identifier')
class BillResource(Resource):
    @bills_ns.doc('get_bill')
    @bills_ns.marshal_with(bill_model)
    def get(self, id):
        """Get bill by ID"""
        bill = Bill.query.get(id)
        if not bill:
            return {'error': 'Bill not found'}, 404
        return bill.to_dict(), 200

@payments_ns.route('/process')
class ProcessPayment(Resource):
    @payments_ns.doc('process_payment')
    @payments_ns.expect(bill_input)
    def post(self):
        """Process payment for a bill"""
        data = request.get_json()
        order_id = data.get('order_id')
        
        if not order_id:
            return {'error': 'order_id is required'}, 400
        
        bill = Bill.query.filter_by(order_id=order_id).first()
        if not bill:
            return {'error': 'Bill not found for this order'}, 404
        
        # If bill is already paid, return success (idempotent)
        if bill.status == 'paid':
            # Still notify Order Service to ensure status is synced
            notify_order_service(order_id, 'paid')
            return {
                'success': True,
                'message': 'Payment already processed',
                'bill': bill.to_dict()
            }, 200
        
        # Create transaction
        transaction = Transaction(
            bill_id=bill.id,
            transaction_ref=f"TXN-{uuid.uuid4().hex[:12].upper()}",
            amount=bill.amount,
            payment_method=data.get('payment_method', bill.payment_method or 'cash'),
            status='success'  # Simulate successful payment
        )
        
        # Update bill
        bill.status = 'paid'
        bill.payment_method = transaction.payment_method
        bill.payment_date = datetime.utcnow()
        bill.updated_at = datetime.utcnow()
        
        db.session.add(transaction)
        db.session.commit()
        
        # Notify Order Service
        notify_order_service(order_id, 'paid')
        
        return {
            'success': True,
            'message': 'Payment processed successfully',
            'bill': bill.to_dict(),
            'transaction': transaction.to_dict()
        }, 200

@transactions_ns.route('/')
class TransactionList(Resource):
    @transactions_ns.doc('list_transactions')
    @transactions_ns.param('bill_id', 'Filter by bill ID')
    @transactions_ns.marshal_list_with(transaction_model)
    def get(self):
        """Get all transactions"""
        bill_id = request.args.get('bill_id', type=int)
        
        if bill_id:
            transactions = Transaction.query.filter_by(bill_id=bill_id).all()
        else:
            transactions = Transaction.query.all()
        
        return [transaction.to_dict() for transaction in transactions], 200

@transactions_ns.route('/<int:id>')
@transactions_ns.response(404, 'Transaction not found')
@transactions_ns.param('id', 'The transaction identifier')
class TransactionResource(Resource):
    @transactions_ns.doc('get_transaction')
    @transactions_ns.marshal_with(transaction_model)
    def get(self, id):
        """Get transaction by ID"""
        transaction = Transaction.query.get(id)
        if not transaction:
            return {'error': 'Transaction not found'}, 404
        return transaction.to_dict(), 200

# Internal endpoints for service communication
@app.route('/internal/bills/create', methods=['POST'])
def create_bill_internal():
    """Internal endpoint for other services to create bill"""
    data = request.get_json()
    
    if not data.get('order_id') or not data.get('user_id') or not data.get('amount'):
        return jsonify({'error': 'order_id, user_id, and amount are required'}), 400
    
    # Check if bill already exists
    existing_bill = Bill.query.filter_by(order_id=data['order_id']).first()
    if existing_bill:
        return jsonify(existing_bill.to_dict()), 200
    
    bill = Bill(
        order_id=data['order_id'],
        user_id=data['user_id'],
        amount=data['amount'],
        payment_method=data.get('payment_method', 'cash'),
        status='pending'
    )
    
    db.session.add(bill)
    db.session.commit()
    
    return jsonify(bill.to_dict()), 201

@app.route('/internal/bills/order/<int:order_id>', methods=['GET'])
def get_bill_by_order_internal(order_id):
    """Internal endpoint to get bill by order ID"""
    bill = Bill.query.filter_by(order_id=order_id).first()
    if not bill:
        return jsonify({'error': 'Bill not found'}), 404
    return jsonify(bill.to_dict()), 200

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
    
    port = app.config['PORT']
    print(f"Payment Service running on http://localhost:{port}")
    print(f"Swagger docs: http://localhost:{port}/api-docs")
    app.run(host='0.0.0.0', port=port, debug=True)

