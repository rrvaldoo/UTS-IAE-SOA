#!/bin/bash

# Bash script to setup virtual environment for all services
echo "Setting up Virtual Environment for Food Delivery System..."

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed or not in PATH"
    exit 1
fi

echo "Found: $(python3 --version)"

# Create main virtual environment
echo ""
echo "Creating main virtual environment..."
if [ -d "venv" ]; then
    echo "Virtual environment already exists. Skipping..."
else
    python3 -m venv venv
    echo "Virtual environment created successfully!"
fi

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo ""
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies for all services
echo ""
echo "Installing dependencies..."

echo ""
echo "[1/6] Installing User Service dependencies..."
pip install -r user-service/requirements.txt

echo ""
echo "[2/6] Installing Restaurant Service dependencies..."
pip install -r restaurant-service/requirements.txt

echo ""
echo "[3/6] Installing Order Service dependencies..."
pip install -r order-service/requirements.txt

echo ""
echo "[4/6] Installing Payment Service dependencies..."
pip install -r payment-service/requirements.txt

echo ""
echo "[5/6] Installing Delivery Service dependencies..."
pip install -r delivery-service/requirements.txt

echo ""
echo "[6/6] Installing API Gateway dependencies..."
pip install -r api-gateway/requirements.txt

echo ""
echo "========================================"
echo "Setup completed successfully!"
echo "========================================"
echo ""
echo "To activate virtual environment, run:"
echo "  source venv/bin/activate"
echo ""
echo "Or use the start script:"
echo "  ./scripts/start-all.sh"
echo ""

