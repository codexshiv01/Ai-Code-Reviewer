#!/bin/bash

# Railway startup script
echo "Starting Code Review Agent on Railway..."

# Set default port if not provided by Railway
export PORT=${PORT:-8000}

echo "Using port: $PORT"

# Start the FastAPI application
exec uvicorn app.main:app --host 0.0.0.0 --port $PORT
