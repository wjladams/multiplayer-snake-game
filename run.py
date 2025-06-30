#!/usr/bin/env python3
"""
Startup script for the Multiplayer Snake/Tron Game
"""

import uvicorn
from database import create_tables

if __name__ == "__main__":
    print("🐍 Starting Multiplayer Snake/Tron Game Server...")
    print("📊 Initializing database...")
    create_tables()
    print("✅ Database initialized!")
    print("🚀 Starting server on http://localhost:8000")
    print("📱 Open your browser and enjoy the game!")
    print("=" * 50)
    
    uvicorn.run(
        "main:app", 
        host="0.0.0.0", 
        port=8000,
        reload=True,  # Enable auto-reload for development
        log_level="info"
    ) 