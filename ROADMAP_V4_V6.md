# AYAAN GROCERY SIMULATOR — V4 / V5 / V6

## V4 — Online foundation
- Registration and login with unique GX player IDs
- Salted PBKDF2 password hashing
- Server-side money, stock, sales and profit
- Buy stock, sell manually, inventory and leaderboard
- SQLite locally; PostgreSQL connection support

## V5 — Customer simulation
- `POST /v5/customers/visit`: one random customer visits
- `POST /v5/customers/visit-many?count=5`: simulate 1–20 visits
- Customers buy only items currently in the player's stock
- Money, remaining stock, total profit and items sold update on the server

Example API request (after logging in):
```http
POST /v5/customers/visit
Authorization: Bearer YOUR_SESSION_TOKEN
```

## V6 — Live leaderboard
- WebSocket endpoint: `/v6/live/leaderboard`
- Sends the top 10 leaderboard every 10 seconds
- Disconnects cleanly when the client closes the connection

WebSocket URL when deployed:
```
wss://YOUR-DEPLOYED-API/v6/live/leaderboard
```

## Current limitations
- This is still an early game backend, not a fully deployed public game.
- V5 customer visits are triggered through an API request; automatic timed arrivals in the terminal client are a next improvement.
- V6 currently streams the leaderboard only. It is not a full real-time multiplayer world.
- Use a persistent PostgreSQL database for online deployment. Local SQLite is for testing.
- Do not publish passwords, database URLs, API keys, or session tokens.
- Free hosting may sleep or impose usage limits; online availability is not guaranteed by the code alone.
