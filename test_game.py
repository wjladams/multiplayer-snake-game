#!/usr/bin/env python3
"""
Simple test script for the game logic
"""

from game_logic import GameLogic
import json

def test_game_logic():
    print("🧪 Testing Game Logic...")
    
    # Initialize game logic
    game_logic = GameLogic()
    
    # Test game code generation
    game_code = game_logic.generate_game_code()
    print(f"✅ Generated game code: {game_code}")
    assert len(game_code) == 6
    
    # Test field configuration
    field_config = game_logic.create_field_config("square")
    print(f"✅ Field config: {field_config}")
    assert field_config["type"] == "square"
    
    # Test game state initialization
    game_state = game_logic.initialize_game_state(1)
    print(f"✅ Game state initialized: {game_state['current_turn']}")
    assert game_state["current_turn"] == 0
    
    # Test player movement
    player_pos = {"x": 10, "y": 10, "direction": "right"}
    new_pos = game_logic.move_player(player_pos, "down")
    print(f"✅ Player moved: {player_pos} -> {new_pos}")
    assert new_pos["y"] == 11
    
    # Test collision detection
    trail = [{"x": 10, "y": 10}, {"x": 10, "y": 11}]
    collision = game_logic.check_collision(new_pos, trail, [])
    print(f"✅ Collision detection: {collision}")
    
    print("🎉 All tests passed!")

if __name__ == "__main__":
    test_game_logic() 