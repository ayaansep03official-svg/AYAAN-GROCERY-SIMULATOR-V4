# AYAAN GROCERY SIMULATOR V4–V6

A terminal-based grocery shop simulator with player accounts, cloud-ready saves, customer simulation and a live leaderboard stream.

## Features
- Open registration and login with unique GX Player IDs
- Passwords stored as salted PBKDF2 hashes
- Server-side player money, stock, sales and profit
- Buy stock and sell items
- V5: random customer rush simulation from the terminal menu
- V6: live leaderboard WebSocket endpoint
- SQLite for local testing; PostgreSQL supported through DATABASE_URL

## Project structure
```
client/main.py          Terminal game client
server/main.py          FastAPI server and core game API
server/database.py      Database connection
server/models.py        Player, inventory and session tables
server/security.py      Password hashing and session tokens
server/main_types.py    Shared authenticated-player dependency
server/v5.py            Customer simulation endpoints
server/v6.py            Live leaderboard WebSocket
requirements.txt        Python dependencies
ROADMAP_V4_V6.md        Version features and limitations
```

## 1. Install (Windows PowerShell)
Use Python 3.11 or newer. Open a terminal in the project folder:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2. Start the API server
From the project root:

```powershell
python -m uvicorn server.main:app --reload
```

API base: http://127.0.0.1:8000  
Interactive API docs: http://127.0.0.1:8000/docs

## 3. Start the terminal game
Open a second terminal in the project root, activate the same virtual environment, then run:

```powershell
python client/main.py
```

Register an account or log in. Each new player starts with Tk 1,000. Your progress is stored by the server database.

## 4. V5 customer rush
After logging in, choose option 6 in the terminal game. The server simulates five customer visits. Customers buy only products currently in your stock. You can also call:

```http
POST /v5/customers/visit
POST /v5/customers/visit-many?count=5
```

## 5. V6 live leaderboard
The WebSocket endpoint sends the top 10 players every 10 seconds:

```
ws://127.0.0.1:8000/v6/live/leaderboard
```

Use `wss://` after deploying behind HTTPS.

## 6. Online deployment
The repository contains the code, not a hosted game server. To let players on different computers connect, deploy the FastAPI server to a public host and connect it to a persistent PostgreSQL database.

Set `DATABASE_URL` in the server host's environment variables to the PostgreSQL connection string from your provider. Never commit database passwords, API keys, or session tokens.

After deployment, set the API URL on each player's computer:

```powershell
$env:GROCERY_API_URL="https://YOUR-DEPLOYED-API-ADDRESS"
python client/main.py
```

Replace the example with your real deployed API address. Local testing uses SQLite automatically and needs no cloud account.

## Important limitations
- V5 customer arrivals are started by choosing the customer-rush option; automatic timed arrivals are a future improvement.
- V6 currently streams the leaderboard; it is not a full real-time multiplayer world.
- Free hosting plans can sleep, impose usage limits, or change their terms. Always check current limits.
- Back up the database before major changes.
