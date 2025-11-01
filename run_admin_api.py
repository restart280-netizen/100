#!/usr/bin/env python3
"""Run the Admin API service."""

import os
import sys
import asyncio
import uvicorn
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Set default environment variables if not provided
if not os.getenv("ADMIN_TOKEN"):
    os.environ["ADMIN_TOKEN"] = "dev-admin-token-12345"

if not os.getenv("DATABASE_URL"):
    os.environ["DATABASE_URL"] = "sqlite:///./admin.db"

if not os.getenv("REDIS_URL"):
    os.environ["REDIS_URL"] = "redis://localhost:6379"

if not os.getenv("SERVICE_NAME"):
    os.environ["SERVICE_NAME"] = "admin-api"

if not os.getenv("LOG_LEVEL"):
    os.environ["LOG_LEVEL"] = "INFO"

if not os.getenv("DEBUG"):
    os.environ["DEBUG"] = "true"

def main():
    """Run the Admin API."""
    print("🚀 Starting Admin API...")
    print(f"📍 Service: {os.getenv('SERVICE_NAME')}")
    print(f"🔗 Database: {os.getenv('DATABASE_URL')}")
    print(f"📦 Redis: {os.getenv('REDIS_URL')}")
    print(f"🌐 API Host: {os.getenv('API_HOST', '0.0.0.0')}")
    print(f"🔌 API Port: {os.getenv('API_PORT', '8000')}")
    print(f"🔐 Admin Token: {os.getenv('ADMIN_TOKEN')[:10]}...")
    
    # Run the API
    uvicorn.run(
        "services.api.main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", 8000)),
        reload=os.getenv("DEBUG", "false").lower() == "true",
        log_level=os.getenv("LOG_LEVEL", "info").lower()
    )

if __name__ == "__main__":
    main()
