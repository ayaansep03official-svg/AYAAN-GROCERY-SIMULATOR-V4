import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from .database import SessionLocal
from .models import Player

router = APIRouter(tags=["V6 - Live Features"])

@router.websocket("/v6/live/leaderboard")
async def live_leaderboard(websocket: WebSocket):
    """Public live leaderboard stream; sends an updated top 10 every 10 seconds."""
    await websocket.accept()
    try:
        while True:
            with SessionLocal() as db:
                players = db.scalars(
                    select(Player)
                    .order_by(Player.total_profit.desc(), Player.money.desc())
                    .limit(10)
                ).all()
                payload = [
                    {
                        "rank": index,
                        "username": player.username,
                        "player_id": player.player_id,
                        "total_profit": player.total_profit,
                        "money": player.money,
                        "items_sold": player.items_sold,
                    }
                    for index, player in enumerate(players, start=1)
                ]
            await websocket.send_json({"type": "leaderboard_update", "players": payload})
            await asyncio.sleep(10)
    except WebSocketDisconnect:
        return
