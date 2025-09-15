#!/usr/bin/env python3
"""
Railway startup script for Code Review Agent
"""
import os
import uvicorn

if __name__ == "__main__":
    # Get port from environment or use default
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    
    print(f"🚀 Starting Code Review Agent on Railway...")
    print(f"📍 Host: {host}, Port: {port}")
    
    # Start the application
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=False
    )
