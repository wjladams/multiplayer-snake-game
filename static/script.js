class GameClient {
    constructor() {
        this.websocket = null;
        this.playerId = null;
        this.gameCode = null;
        this.gameState = null;
        this.playerNumber = null;
        this.isHost = false;
        this.canvas = null;
        this.ctx = null;
        this.gameRunning = false;
        this.currentDirection = null;
        this.lastDirection = null;
        
        this.initializeEventListeners();
        this.generatePlayerId();
        this.checkForPrefillGameCode();
    }
    
    checkForPrefillGameCode() {
        // Check if game code is prefill from URL
        if (window.PREFILL_GAME_CODE) {
            document.getElementById('game-code').value = window.PREFILL_GAME_CODE;
            this.showJoinForm();
        }
    }
    
    generatePlayerId() {
        this.playerId = 'player_' + Math.random().toString(36).substr(2, 9);
    }
    
    initializeEventListeners() {
        // Main menu buttons
        document.getElementById('create-game-btn').addEventListener('click', () => this.showCreateForm());
        document.getElementById('join-game-btn').addEventListener('click', () => this.showJoinForm());
        
        // Form submissions
        document.getElementById('create-form').addEventListener('submit', (e) => this.handleCreateGame(e));
        document.getElementById('join-form').addEventListener('submit', (e) => this.handleJoinGame(e));
        
        // Copy link button
        document.getElementById('copy-link-btn').addEventListener('click', () => this.copyShareLink());
        
        // Game controls
        document.addEventListener('keydown', (e) => this.handleKeyPress(e));
        document.getElementById('pause-btn').addEventListener('click', () => this.togglePause());
        
        // Game over buttons
        document.getElementById('play-again-btn').addEventListener('click', () => this.playAgain());
    }
    
    showCreateForm() {
        this.hideAllSections();
        document.getElementById('create-game-form').classList.remove('hidden');
    }
    
    showJoinForm() {
        this.hideAllSections();
        document.getElementById('join-game-form').classList.remove('hidden');
    }
    
    showMainMenu() {
        this.hideAllSections();
        document.getElementById('main-menu').classList.remove('hidden');
    }
    
    hideAllSections() {
        const sections = ['main-menu', 'create-game-form', 'join-game-form', 'game-lobby', 'game-section', 'game-over'];
        sections.forEach(id => document.getElementById(id).classList.add('hidden'));
    }
    
    async handleCreateGame(e) {
        e.preventDefault();
        const playerName = document.getElementById('host-name').value;
        const fieldType = document.getElementById('field-type').value;
        
        try {
            const response = await fetch('/api/games/create', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                body: `player_name=${encodeURIComponent(playerName)}`
            });
            
            if (!response.ok) {
                throw new Error('Failed to create game');
            }
            
            const data = await response.json();
            this.gameCode = data.game_code;
            this.playerId = data.player_id;
            this.isHost = true;
            this.playerNumber = 1;
            
            this.showLobby();
            this.connectWebSocket();
            
        } catch (error) {
            alert('Error creating game: ' + error.message);
        }
    }
    
    async handleJoinGame(e) {
        e.preventDefault();
        const playerName = document.getElementById('guest-name').value;
        const gameCode = document.getElementById('game-code').value.toUpperCase();
        
        try {
            const response = await fetch(`/api/games/${gameCode}/join`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                body: `player_name=${encodeURIComponent(playerName)}`
            });
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Failed to join game');
            }
            
            const data = await response.json();
            this.gameCode = data.game_code;
            this.playerId = data.player_id;
            this.isHost = false;
            this.playerNumber = 2;
            
            this.showLobby();
            this.connectWebSocket();
            
        } catch (error) {
            alert('Error joining game: ' + error.message);
        }
    }
    
    showLobby() {
        this.hideAllSections();
        document.getElementById('game-lobby').classList.remove('hidden');
        document.getElementById('lobby-game-code').textContent = this.gameCode;
        
        // Set share URL
        const shareUrl = `${window.location.origin}/game/${this.gameCode}`;
        document.getElementById('share-url').value = shareUrl;
        
        this.updateLobbyStatus();
    }
    
    async updateLobbyStatus() {
        if (!this.gameCode) return;
        
        try {
            const response = await fetch(`/api/games/${this.gameCode}/status`);
            const data = await response.json();
            
            document.getElementById('lobby-status').textContent = data.status;
            
            // Update players list
            const playersList = document.getElementById('players-list');
            playersList.innerHTML = '';
            data.players.forEach(player => {
                const li = document.createElement('li');
                li.textContent = `${player.name} ${player.is_host ? '(Host)' : ''}`;
                playersList.appendChild(li);
            });
            
            // Check if game started
            if (data.status === 'active') {
                this.startGame();
            }
            
        } catch (error) {
            console.error('Error updating lobby status:', error);
        }
    }
    
    connectWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/${this.playerId}`;
        
        this.websocket = new WebSocket(wsUrl);
        
        this.websocket.onopen = () => {
            console.log('WebSocket connected');
            this.websocket.send(JSON.stringify({
                type: 'join_game',
                game_code: this.gameCode
            }));
        };
        
        this.websocket.onmessage = (event) => {
            const message = JSON.parse(event.data);
            this.handleWebSocketMessage(message);
        };
        
        this.websocket.onclose = () => {
            console.log('WebSocket disconnected');
        };
        
        this.websocket.onerror = (error) => {
            console.error('WebSocket error:', error);
        };
    }
    
    handleWebSocketMessage(message) {
        switch (message.type) {
            case 'joined_game':
                console.log('Joined game via WebSocket');
                break;
                
            case 'countdown':
                this.showCountdown(message.count);
                break;
                
            case 'game_start':
                this.startGame();
                break;
                
            case 'game_state':
                this.updateGameState(message.data);
                break;
                
            case 'game_end':
                this.endGame(message.winner);
                break;
        }
    }
    
    showCountdown(count) {
        const countdown = document.getElementById('countdown');
        const countdownNumber = document.getElementById('countdown-number');
        
        countdown.classList.remove('hidden');
        countdownNumber.textContent = count;
        
        if (count <= 1) {
            setTimeout(() => {
                countdown.classList.add('hidden');
            }, 1000);
        }
    }
    
    startGame() {
        this.hideAllSections();
        document.getElementById('game-section').classList.remove('hidden');
        
        this.canvas = document.getElementById('game-canvas');
        this.ctx = this.canvas.getContext('2d');
        this.gameRunning = true;
        
        this.initializeCanvas();
    }
    
    initializeCanvas() {
        // Set canvas size
        this.canvas.width = 800;
        this.canvas.height = 600;
        
        // Set initial direction based on player number
        if (this.playerNumber === 1) {
            this.currentDirection = 'right';
        } else {
            this.currentDirection = 'left';
        }
        this.lastDirection = this.currentDirection;
    }
    
    updateGameState(gameData) {
        this.gameState = gameData;
        this.renderGame();
    }
    
    renderGame() {
        if (!this.gameState || !this.ctx) return;
        
        // Clear canvas
        this.ctx.fillStyle = '#000';
        this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);
        
        const cellSize = Math.min(this.canvas.width / 100, this.canvas.height / 100);
        
        // Draw grid (optional)
        this.ctx.strokeStyle = '#333';
        this.ctx.lineWidth = 1;
        for (let i = 0; i <= 100; i++) {
            this.ctx.beginPath();
            this.ctx.moveTo(i * cellSize, 0);
            this.ctx.lineTo(i * cellSize, this.canvas.height);
            this.ctx.stroke();
            
            this.ctx.beginPath();
            this.ctx.moveTo(0, i * cellSize);
            this.ctx.lineTo(this.canvas.width, i * cellSize);
            this.ctx.stroke();
        }
        
        // Draw player 1 trail
        this.ctx.fillStyle = '#ff6b6b';
        this.gameState.player1.trail.forEach(pos => {
            this.ctx.fillRect(pos.x * cellSize, pos.y * cellSize, cellSize, cellSize);
        });
        
        // Draw player 2 trail
        this.ctx.fillStyle = '#4ecdc4';
        this.gameState.player2.trail.forEach(pos => {
            this.ctx.fillRect(pos.x * cellSize, pos.y * cellSize, cellSize, cellSize);
        });
        
        // Draw player heads with different colors
        this.ctx.fillStyle = '#ff4757';  // Brighter red for P1 head
        this.ctx.fillRect(
            this.gameState.player1.position.x * cellSize,
            this.gameState.player1.position.y * cellSize,
            cellSize, cellSize
        );
        
        this.ctx.fillStyle = '#2ed573';  // Brighter green for P2 head
        this.ctx.fillRect(
            this.gameState.player2.position.x * cellSize,
            this.gameState.player2.position.y * cellSize,
            cellSize, cellSize
        );
        
        // Add a border around heads to make them more visible
        this.ctx.strokeStyle = '#fff';
        this.ctx.lineWidth = 2;
        this.ctx.strokeRect(
            this.gameState.player1.position.x * cellSize,
            this.gameState.player1.position.y * cellSize,
            cellSize, cellSize
        );
        this.ctx.strokeRect(
            this.gameState.player2.position.x * cellSize,
            this.gameState.player2.position.y * cellSize,
            cellSize, cellSize
        );
        
        // Update scores
        document.getElementById('player1-score').textContent = 
            `Player 1: ${this.gameState.player1.trail.length} segments`;
        document.getElementById('player2-score').textContent = 
            `Player 2: ${this.gameState.player2.trail.length} segments`;
    }
    
    handleKeyPress(e) {
        if (!this.gameRunning) return;
        
        let newDirection = null;
        
        switch (e.key) {
            case 'ArrowUp':
            case 'w':
            case 'W':
                newDirection = 'up';
                break;
            case 'ArrowDown':
            case 's':
            case 'S':
                newDirection = 'down';
                break;
            case 'ArrowLeft':
            case 'a':
            case 'A':
                newDirection = 'left';
                break;
            case 'ArrowRight':
            case 'd':
            case 'D':
                newDirection = 'right';
                break;
        }
        
        if (newDirection && this.isValidDirection(newDirection)) {
            this.currentDirection = newDirection;
            this.sendPlayerInput(newDirection);
        }
    }
    
    isValidDirection(newDirection) {
        // Prevent 180-degree turns
        const opposites = {
            'up': 'down',
            'down': 'up',
            'left': 'right',
            'right': 'left'
        };
        
        return this.lastDirection !== opposites[newDirection];
    }
    
    sendPlayerInput(direction) {
        if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
            this.websocket.send(JSON.stringify({
                type: 'player_input',
                direction: direction,
                player_number: this.playerNumber
            }));
        }
        this.lastDirection = direction;
    }
    
    togglePause() {
        // Implement pause functionality
        console.log('Pause toggled');
    }
    
    endGame(winner) {
        this.gameRunning = false;
        this.hideAllSections();
        document.getElementById('game-over').classList.remove('hidden');
        
        const winnerText = document.getElementById('winner-announcement');
        if (winner === 0) {
            winnerText.textContent = "It's a tie!";
        } else if (winner === this.playerNumber) {
            winnerText.textContent = "You won! 🎉";
        } else {
            winnerText.textContent = "You lost! 😢";
        }
    }
    
    playAgain() {
        // Implement play again functionality
        this.showMainMenu();
    }
    
    copyShareLink() {
        const shareUrl = document.getElementById('share-url');
        shareUrl.select();
        document.execCommand('copy');
        
        const copyBtn = document.getElementById('copy-link-btn');
        const originalText = copyBtn.textContent;
        copyBtn.textContent = 'Copied!';
        setTimeout(() => {
            copyBtn.textContent = originalText;
        }, 2000);
    }
}

// Initialize the game client when the page loads
document.addEventListener('DOMContentLoaded', () => {
    window.gameClient = new GameClient();
});

// Global function for back button
function showMainMenu() {
    window.gameClient.showMainMenu();
} 