#!/bin/bash

# Render startup script for FastAPI application
echo "Starting Code Review Agent on Render..."

# Set default port if not provided
export PORT=${PORT:-8000}

# Start the FastAPI application
exec uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 2
