from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from .database import get_db
from .models import LoginSession, Player
from .security import hash_token

bearer = HTTPBearer(auto_error=False)

def current_player_dependency(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> Player:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Please log in.")
    session = db.scalar(
        select(LoginSession).where(LoginSession.token_hash == hash_token(credentials.credentials))
    )
    if session is None:
        raise HTTPException(status_code=401, detail="Session expired. Please log in again.")
    return session.player
