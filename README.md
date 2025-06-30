# Multiplayer Snake/Tron Game

A real-time multiplayer game server with client support for Snake or Tron-style gameplay.

## Features

- Real-time 2-player gameplay via WebSocket
- Shareable game links for easy matchmaking
- Configurable game fields and behaviors
- SQLite database with SQLAlchemy ORM (easily upgradeable)
- Countdown system before game start
- Responsive web client

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Initialize the database:
```bash
python -m alembic upgrade head
```

3. Start the server:
```bash
python main.py
```

4. Open your browser to `http://localhost:8000`

## Game Flow

1. Player 1 creates a new game and gets a shareable link
2. Player 2 joins using the shared link
3. Both players wait for the countdown
4. Game starts with synchronized movement
5. Game ends when a player crashes or wins

## Controls

- **Arrow Keys**: Move your snake/bike
- **WASD**: Alternative movement controls
- **Space**: Pause (if enabled)

## Architecture

- **Server**: FastAPI with WebSocket support
- **Database**: SQLAlchemy ORM with SQLite
- **Client**: HTML5 Canvas with JavaScript
- **Real-time**: WebSocket for game state synchronization 