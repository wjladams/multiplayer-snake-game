import json
import random
import string
from typing import Dict, List, Tuple, Optional
from datetime import datetime
import math

class GameLogic:
    def __init__(self, field_width: int = 100, field_height: int = 100):
        self.field_width = field_width
        self.field_height = field_height
        self.directions = {
            "up": (0, -1),
            "down": (0, 1),
            "left": (-1, 0),
            "right": (1, 0)
        }
    
    def generate_game_code(self) -> str:
        """Generate a unique 6-character game code"""
        return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    
    def initialize_game_state(self, game_id: int) -> Dict:
        """Initialize a new game state"""
        # Player 1 starts at top-left, Player 2 at bottom-right
        player1_pos = {"x": 5, "y": 5, "direction": "right"}
        player2_pos = {"x": self.field_width - 5, "y": self.field_height - 5, "direction": "left"}
        
        return {
            "game_id": game_id,
            "current_turn": 0,
            "player1_position": json.dumps(player1_pos),
            "player2_position": json.dumps(player2_pos),
            "player1_trail": json.dumps([player1_pos]),
            "player2_trail": json.dumps([player2_pos]),
            "winner": None,
            "game_data": json.dumps({
                "field_width": self.field_width,
                "field_height": self.field_height,
                "game_type": "snake",  # or "tron"
                "speed": 1,
                "food_positions": []
            })
        }
    
    def move_player(self, player_pos: Dict, direction: str) -> Dict:
        """Move a player in the specified direction"""
        if direction not in self.directions:
            return player_pos
        
        dx, dy = self.directions[direction]
        new_x = player_pos["x"] + dx
        new_y = player_pos["y"] + dy
        
        # Wrap around edges (for now - can be configurable)
        new_x = new_x % self.field_width
        new_y = new_y % self.field_height
        
        return {
            "x": new_x,
            "y": new_y,
            "direction": direction
        }
    
    def check_collision(self, player_pos: Dict, player_trail: List[Dict], 
                       other_trail: List[Dict]) -> bool:
        """Check if player has collided with walls, self, or other player"""
        pos = (player_pos["x"], player_pos["y"])
        
        # Check collision with own trail (but not the current position)
        for i, trail_pos in enumerate(player_trail[:-1]):  # Exclude current position
            if (trail_pos["x"], trail_pos["y"]) == pos:
                return True
        
        # Check collision with other player's trail
        for trail_pos in other_trail:
            if (trail_pos["x"], trail_pos["y"]) == pos:
                return True
        
        return False
    
    def update_game_state(self, game_state: Dict, player1_input: str = None, 
                         player2_input: str = None) -> Dict:
        """Update game state based on player inputs - real-time movement with continuous growth"""
        # Parse current positions and trails
        p1_pos = json.loads(game_state["player1_position"])
        p2_pos = json.loads(game_state["player2_position"])
        p1_trail = json.loads(game_state["player1_trail"])
        p2_trail = json.loads(game_state["player2_trail"])
        game_data = json.loads(game_state["game_data"])
        
        # Update directions based on inputs (only change direction, don't move yet)
        if player1_input:
            p1_pos["direction"] = player1_input
        if player2_input:
            p2_pos["direction"] = player2_input
        
        # Move both players in their current direction
        p1_pos = self.move_player(p1_pos, p1_pos["direction"])
        p2_pos = self.move_player(p2_pos, p2_pos["direction"])
        
        # Check for collisions
        p1_collision = self.check_collision(p1_pos, p1_trail, p2_trail)
        p2_collision = self.check_collision(p2_pos, p2_trail, p1_trail)
        
        # Debug logging
        if p1_collision or p2_collision:
            print(f"Collision detected - P1: {p1_collision}, P2: {p2_collision}")
            print(f"P1 pos: {p1_pos}, P1 trail length: {len(p1_trail)}")
            print(f"P2 pos: {p2_pos}, P2 trail length: {len(p2_trail)}")
        
        # Update trails (always add current position to trail)
        p1_trail.append(p1_pos.copy())
        p2_trail.append(p2_pos.copy())
        
        # Implement continuous growth with decreasing rate
        current_turn = game_state["current_turn"]
        
        # Growth logic: grow every few turns, with slower growth as snake gets longer
        # Base growth interval increases as snake gets longer
        p1_growth_interval = max(5, len(p1_trail) // 15)  # Slower growth as snake gets longer
        p2_growth_interval = max(5, len(p2_trail) // 15)
        
        # Check if it's time to grow (but don't remove tail - let it grow continuously)
        # The growth happens naturally by not removing tail segments
        
        # Only limit maximum length for performance reasons
        max_trail_length = 1000  # Much higher limit for continuous growth
        if len(p1_trail) > max_trail_length:
            p1_trail = p1_trail[-max_trail_length:]
        if len(p2_trail) > max_trail_length:
            p2_trail = p2_trail[-max_trail_length:]
        
        # Determine winner
        winner = None
        if p1_collision and p2_collision:
            winner = 0  # Tie
        elif p1_collision:
            winner = 2
        elif p2_collision:
            winner = 1
        
        # Update game state
        updated_state = {
            "current_turn": game_state["current_turn"] + 1,
            "player1_position": json.dumps(p1_pos),
            "player2_position": json.dumps(p2_pos),
            "player1_trail": json.dumps(p1_trail),
            "player2_trail": json.dumps(p2_trail),
            "winner": winner,
            "game_data": json.dumps(game_data)
        }
        
        return updated_state
    
    def get_game_status_for_client(self, game_state: Dict) -> Dict:
        """Format game state for client consumption"""
        return {
            "turn": game_state["current_turn"],
            "player1": {
                "position": json.loads(game_state["player1_position"]),
                "trail": json.loads(game_state["player1_trail"])
            },
            "player2": {
                "position": json.loads(game_state["player2_position"]),
                "trail": json.loads(game_state["player2_trail"])
            },
            "winner": game_state["winner"],
            "game_data": json.loads(game_state["game_data"])
        }
    
    def validate_field_config(self, config: Dict) -> bool:
        """Validate field configuration"""
        required_fields = ["width", "height", "type"]
        return all(field in config for field in required_fields)
    
    def create_field_config(self, field_type: str = "square", 
                           width: int = 100, height: int = 100) -> Dict:
        """Create a field configuration"""
        configs = {
            "square": {
                "width": width,
                "height": height,
                "type": "square",
                "wrap_edges": True,
                "obstacles": []
            },
            "rectangle": {
                "width": width * 2,
                "height": height,
                "type": "rectangle",
                "wrap_edges": True,
                "obstacles": []
            },
            "maze": {
                "width": width,
                "height": height,
                "type": "maze",
                "wrap_edges": False,
                "obstacles": self.generate_maze_obstacles(width, height)
            }
        }
        
        return configs.get(field_type, configs["square"])
    
    def generate_maze_obstacles(self, width: int, height: int) -> List[Dict]:
        """Generate maze-like obstacles"""
        obstacles = []
        # Simple maze generation - can be enhanced
        for i in range(0, width, 20):
            for j in range(0, height, 20):
                if random.random() < 0.3:  # 30% chance of obstacle
                    obstacles.append({"x": i, "y": j, "width": 5, "height": 5})
        
        return obstacles 