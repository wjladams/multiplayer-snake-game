from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Depends, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
import json
import asyncio
from typing import Dict, List
import uuid

from database import get_db, create_tables, Game, Player, GameState, SessionLocal
from game_logic import GameLogic

app = FastAPI(title="Multiplayer Snake/Tron Game")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.game_connections: Dict[str, List[str]] = {}  # game_code -> [player_ids]
        self.player_games: Dict[str, str] = {}  # player_id -> game_code
    
    async def connect(self, websocket: WebSocket, player_id: str):
        await websocket.accept()
        self.active_connections[player_id] = websocket
    
    def disconnect(self, player_id: str):
        if player_id in self.active_connections:
            del self.active_connections[player_id]
        
        # Remove from game connections
        if player_id in self.player_games:
            game_code = self.player_games[player_id]
            if game_code in self.game_connections:
                self.game_connections[game_code] = [
                    pid for pid in self.game_connections[game_code] 
                    if pid != player_id
                ]
            del self.player_games[player_id]
    
    async def send_personal_message(self, message: str, player_id: str):
        if player_id in self.active_connections:
            await self.active_connections[player_id].send_text(message)
    
    async def broadcast_to_game(self, message: str, game_code: str):
        if game_code in self.game_connections:
            for player_id in self.game_connections[game_code]:
                await self.send_personal_message(message, player_id)
    
    def add_player_to_game(self, player_id: str, game_code: str):
        self.player_games[player_id] = game_code
        if game_code not in self.game_connections:
            self.game_connections[game_code] = []
        self.game_connections[game_code].append(player_id)

manager = ConnectionManager()
game_logic = GameLogic()

# Game state management
active_games: Dict[str, Dict] = {}
game_tasks: Dict[str, asyncio.Task] = {}
player_inputs: Dict[str, Dict] = {}  # game_code -> {player_id: direction}

@app.on_event("startup")
async def startup_event():
    create_tables()

@app.get("/", response_class=HTMLResponse)
async def get_home():
    with open("static/index.html", "r") as f:
        return HTMLResponse(content=f.read())

@app.get("/game/{game_code}", response_class=HTMLResponse)
async def get_game_page(game_code: str):
    """Direct access to game page with game code"""
    with open("static/index.html", "r") as f:
        content = f.read()
        # Inject game code into the page
        content = content.replace('</head>', 
            f'<script>window.PREFILL_GAME_CODE = "{game_code}";</script></head>')
        return HTMLResponse(content=content)

@app.post("/api/games/create")
async def create_game(player_name: str = Form(...), db: Session = Depends(get_db)):
    """Create a new game and return the game code"""
    game_code = game_logic.generate_game_code()
    
    # Create game in database
    game = Game(
        game_code=game_code,
        status="waiting",
        field_config=json.dumps(game_logic.create_field_config())
    )
    db.add(game)
    db.commit()
    db.refresh(game)
    
    # Create host player
    player = Player(
        game_id=game.id,
        player_name=player_name,
        player_number=1,
        is_host=True
    )
    db.add(player)
    db.commit()
    
    return {
        "game_code": game_code,
        "game_id": game.id,
        "player_id": player.id,
        "share_url": f"/game/{game_code}"
    }

@app.post("/api/games/{game_code}/join")
async def join_game(game_code: str, player_name: str = Form(...), db: Session = Depends(get_db)):
    """Join an existing game"""
    game = db.query(Game).filter(Game.game_code == game_code).first()
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    
    if game.status != "waiting":
        raise HTTPException(status_code=400, detail="Game already started")
    
    # Check if game is full
    player_count = db.query(Player).filter(Player.game_id == game.id).count()
    if player_count >= 2:
        raise HTTPException(status_code=400, detail="Game is full")
    
    # Create player
    player = Player(
        game_id=game.id,
        player_name=player_name,
        player_number=2,
        is_host=False
    )
    db.add(player)
    db.commit()
    
    # If both players joined, start countdown
    if player_count + 1 == 2:
        game.status = "countdown"
        db.commit()
        # Start countdown task
        asyncio.create_task(start_game_countdown(game_code))
    
    return {
        "game_code": game_code,
        "game_id": game.id,
        "player_id": player.id,
        "status": game.status
    }

@app.get("/api/games/{game_code}/status")
async def get_game_status(game_code: str, db: Session = Depends(get_db)):
    """Get current game status"""
    game = db.query(Game).filter(Game.game_code == game_code).first()
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    
    players = db.query(Player).filter(Player.game_id == game.id).all()
    game_state = db.query(GameState).filter(GameState.game_id == game.id).first()
    
    return {
        "status": game.status,
        "players": [
            {
                "id": p.id,
                "name": p.player_name,
                "player_number": p.player_number,
                "is_host": p.is_host
            } for p in players
        ],
        "game_state": game_logic.get_game_status_for_client(game_state.__dict__) if game_state else None
    }

async def start_game_countdown(game_code: str):
    """Start countdown before game begins"""
    for i in range(5, 0, -1):
        await manager.broadcast_to_game(
            json.dumps({
                "type": "countdown",
                "count": i
            }),
            game_code
        )
        await asyncio.sleep(1)
    
    # Start the game
    await manager.broadcast_to_game(
        json.dumps({
            "type": "game_start"
        }),
        game_code
    )
    
    # Initialize game state and start game loop
    await initialize_game(game_code)

async def initialize_game(game_code: str):
    """Initialize game state and start game loop"""
    db = next(get_db())
    game = db.query(Game).filter(Game.game_code == game_code).first()
    
    if not game:
        return
    
    # Create initial game state
    game_state_data = game_logic.initialize_game_state(game.id)
    game_state = GameState(**game_state_data)
    db.add(game_state)
    db.commit()
    
    # Update game status
    game.status = "active"
    game.started_at = db.query(Game).filter(Game.id == game.id).first().created_at
    db.commit()
    
    # Start game loop
    game_tasks[game_code] = asyncio.create_task(game_loop(game_code))

async def game_loop(game_code: str):
    """Main game loop"""
    db = next(get_db())
    game = db.query(Game).filter(Game.game_code == game_code).first()
    
    if not game:
        return
    
    game_state = db.query(GameState).filter(GameState.game_id == game.id).first()
    
    while game.status == "active" and game_state.winner is None:
        # Get current game state
        current_state = {
            "current_turn": game_state.current_turn,
            "player1_position": game_state.player1_position,
            "player2_position": game_state.player2_position,
            "player1_trail": game_state.player1_trail,
            "player2_trail": game_state.player2_trail,
            "winner": game_state.winner,
            "game_data": game_state.game_data
        }
        
        # Process player inputs
        player1_input = None
        player2_input = None
        
        if game_code in player_inputs:
            game_inputs = player_inputs[game_code]
            player1_input = game_inputs.get("player1")
            player2_input = game_inputs.get("player2")
            
            # Clear processed inputs
            player_inputs[game_code] = {}
        
        # Update game state with inputs (always update for continuous movement)
        updated_state = game_logic.update_game_state(
            current_state, 
            player1_input, 
            player2_input
        )
        
        # Update database
        game_state.current_turn = updated_state["current_turn"]
        game_state.player1_position = updated_state["player1_position"]
        game_state.player2_position = updated_state["player2_position"]
        game_state.player1_trail = updated_state["player1_trail"]
        game_state.player2_trail = updated_state["player2_trail"]
        game_state.winner = updated_state["winner"]
        game_state.game_data = updated_state["game_data"]
        db.commit()
        
        # Use updated state for broadcasting
        current_state = updated_state
        
        # Broadcast current state
        await manager.broadcast_to_game(
            json.dumps({
                "type": "game_state",
                "data": game_logic.get_game_status_for_client(current_state)
            }),
            game_code
        )
        
        # Wait for next frame
        await asyncio.sleep(0.1)  # 10 FPS - faster for real-time movement
        
        # Refresh from database
        db.refresh(game_state)
        db.refresh(game)
    
    # Game ended
    if game_state.winner is not None:
        await manager.broadcast_to_game(
            json.dumps({
                "type": "game_end",
                "winner": game_state.winner
            }),
            game_code
        )
        
        game.status = "finished"
        game.ended_at = db.query(Game).filter(Game.id == game.id).first().created_at
        db.commit()

@app.websocket("/ws/{player_id}")
async def websocket_endpoint(websocket: WebSocket, player_id: str):
    await manager.connect(websocket, player_id)
    
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message["type"] == "join_game":
                game_code = message["game_code"]
                manager.add_player_to_game(player_id, game_code)
                
                # Send confirmation
                await manager.send_personal_message(
                    json.dumps({
                        "type": "joined_game",
                        "game_code": game_code
                    }),
                    player_id
                )
            
            elif message["type"] == "player_input":
                # Handle player input for movement
                game_code = manager.player_games.get(player_id)
                if game_code:
                    direction = message.get("direction")
                    player_number = message.get("player_number")
                    
                    # Store the input for the game loop
                    if game_code not in player_inputs:
                        player_inputs[game_code] = {}
                    
                    # Store by player number for easier processing
                    player_inputs[game_code][f"player{player_number}"] = direction
                    
                    print(f"Player {player_number} input: {direction} for game {game_code}")
            
    except WebSocketDisconnect:
        manager.disconnect(player_id)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 