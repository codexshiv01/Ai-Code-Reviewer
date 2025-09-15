#!/bin/bash

# Render build script
echo "Installing dependencies for Code Review Agent..."

# Upgrade pip
pip install --upgrade pip

# Install requirements
pip install -r requirements.txt

echo "Build completed successfully!"
