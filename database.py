from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

# Database URL - using SQLite for now, easily changeable
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./game.db")

engine = create_engine(
    DATABASE_URL, 
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database Models
class Game(Base):
    __tablename__ = "games"
    
    id = Column(Integer, primary_key=True, index=True)
    game_code = Column(String, unique=True, index=True)  # Shareable code
    status = Column(String, default="waiting")  # waiting, countdown, active, finished
    field_config = Column(Text, default="{}")  # JSON config for field shape/behavior
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)
    
    # Relationships
    players = relationship("Player", back_populates="game")
    game_state = relationship("GameState", back_populates="game", uselist=False)

class Player(Base):
    __tablename__ = "players"
    
    id = Column(Integer, primary_key=True, index=True)
    game_id = Column(Integer, ForeignKey("games.id"))
    player_name = Column(String)
    player_number = Column(Integer)  # 1 or 2
    is_host = Column(Boolean, default=False)
    joined_at = Column(DateTime, default=datetime.utcnow)
    last_active = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    game = relationship("Game", back_populates="players")

class GameState(Base):
    __tablename__ = "game_states"
    
    id = Column(Integer, primary_key=True, index=True)
    game_id = Column(Integer, ForeignKey("games.id"))
    current_turn = Column(Integer, default=0)
    player1_position = Column(String)  # JSON: {"x": 10, "y": 10, "direction": "right"}
    player2_position = Column(String)  # JSON: {"x": 90, "y": 90, "direction": "left"}
    player1_trail = Column(Text)  # JSON array of positions
    player2_trail = Column(Text)  # JSON array of positions
    winner = Column(Integer, nullable=True)  # 1, 2, or null
    game_data = Column(Text, default="{}")  # Additional game state
    
    # Relationships
    game = relationship("Game", back_populates="game_state")

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Create tables
def create_tables():
    Base.metadata.create_all(bind=engine) 