#!/bin/bash

# Bash script to start frontend server
echo "Starting Frontend Server..."

# Check if virtual environment exists
if [ -d "venv" ]; then
    echo "Using virtual environment..."
    source venv/bin/activate
    PYTHON_CMD="python"
else
    echo "Using system Python..."
    PYTHON_CMD="python3"
fi

# Change to frontend directory
cd frontend

echo ""
echo "Frontend server starting on http://localhost:8000"
echo "Press Ctrl+C to stop the server"
echo ""

# Start HTTP server
$PYTHON_CMD -m http.server 8000

