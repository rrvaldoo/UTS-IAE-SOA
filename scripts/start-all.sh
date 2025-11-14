#!/bin/bash

echo "Starting Food Delivery System Services..."

# Check if virtual environment exists and activate it
if [ -d "venv" ]; then
    echo "Using virtual environment..."
    source venv/bin/activate
    PYTHON_CMD="python"
else
    echo "Virtual environment not found. Using system Python..."
    PYTHON_CMD="python3"
fi

# Start API Gateway
echo "Starting API Gateway on port 3000..."
cd api-gateway
$PYTHON_CMD app.py &
GATEWAY_PID=$!
cd ..

sleep 2

# Start User Service
echo "Starting User Service on port 3001..."
cd user-service
$PYTHON_CMD app.py &
USER_PID=$!
cd ..

sleep 2

# Start Restaurant Service
echo "Starting Restaurant Service on port 3002..."
cd restaurant-service
$PYTHON_CMD app.py &
RESTAURANT_PID=$!
cd ..

sleep 2

# Start Order Service
echo "Starting Order Service on port 3003..."
cd order-service
$PYTHON_CMD app.py &
ORDER_PID=$!
cd ..

sleep 2

# Start Payment Service
echo "Starting Payment Service on port 3004..."
cd payment-service
$PYTHON_CMD app.py &
PAYMENT_PID=$!
cd ..

sleep 2

# Start Delivery Service
echo "Starting Delivery Service on port 3005..."
cd delivery-service
$PYTHON_CMD app.py &
DELIVERY_PID=$!
cd ..

sleep 3

echo ""
echo "All services started!"
echo "API Gateway: http://localhost:3000"
echo "Frontend: Open frontend/index.html in browser"
echo ""
echo "Press Ctrl+C to stop all services..."

# Wait for interrupt
trap "kill $GATEWAY_PID $USER_PID $RESTAURANT_PID $ORDER_PID $PAYMENT_PID $DELIVERY_PID; exit" INT
wait

