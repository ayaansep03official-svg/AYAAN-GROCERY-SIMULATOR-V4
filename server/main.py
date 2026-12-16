import secrets
import string
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from .database import Base, engine, get_db
from .models import Inventory, LoginSession, Player
from .security import hash_password, verify_password, new_session_token, hash_token
from .v5 import router as v5_router
from .v6 import router as v6_router

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Ayaan Grocery Simulator API", version="6.0.0")
bearer = HTTPBearer(auto_error=False)
app.include_router(v5_router)
app.include_router(v6_router)

ITEMS = {
    "water": {"buy": 15, "sell": 22},
    "cookie": {"buy": 20, "sell": 30},
    "milk": {"buy": 45, "sell": 60},
    "rice": {"buy": 55, "sell": 72},
    "egg": {"buy": 10, "sell": 14},
    "oil": {"buy": 120, "sell": 150},
}

class RegisterInput(BaseModel):
    username: str = Field(min_length=3, max_length=24, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=8, max_length=128)

class LoginInput(BaseModel):
    username: str = Field(min_length=3, max_length=24)
    password: str = Field(min_length=8, max_length=128)

class TradeInput(BaseModel):
    item: str = Field(min_length=1, max_length=32)
    quantity: int = Field(gt=0, le=500)

def make_player_id(db: Session) -> str:
    alphabet = string.ascii_uppercase + string.digits
    for _ in range(20):
        candidate = "GX-" + "".join(secrets.choice(alphabet) for _ in range(8))
        if db.scalar(select(Player).where(Player.player_id == candidate)) is None:
            return candidate
    raise HTTPException(status_code=503, detail="Could not create a player ID. Try again.")

def current_player(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> Player:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Please log in.")
    session = db.scalar(select(LoginSession).where(LoginSession.token_hash == hash_token(credentials.credentials)))
    if session is None:
        raise HTTPException(status_code=401, detail="Session expired. Please log in again.")
    return session.player

def player_summary(player: Player) -> dict:
    return {
        "player_id": player.player_id,
        "username": player.username,
        "money": player.money,
        "total_profit": player.total_profit,
        "items_sold": player.items_sold,
        "inventory": {row.item_name: row.quantity for row in player.inventory},
    }

@app.get("/")
def home():
    return {"game": "AYAAN GROCERY SIMULATOR V4-V6", "status": "online", "docs": "/docs"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/register")
def register(data: RegisterInput, db: Session = Depends(get_db)):
    username = data.username.strip()
    if db.scalar(select(Player).where(Player.username == username)):
        raise HTTPException(status_code=409, detail="That username is already taken.")
    player = Player(player_id=make_player_id(db), username=username, password_hash=hash_password(data.password), money=1000)
    db.add(player)
    db.flush()
    for item in ITEMS:
        db.add(Inventory(player_id=player.id, item_name=item, quantity=0))
    token = new_session_token()
    db.add(LoginSession(player_id=player.id, token_hash=hash_token(token)))
    db.commit()
    db.refresh(player)
    return {"message": "Account created!", "token": token, "player": player_summary(player)}

@app.post("/login")
def login(data: LoginInput, db: Session = Depends(get_db)):
    player = db.scalar(select(Player).where(Player.username == data.username.strip()))
    if player is None or not verify_password(data.password, player.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect username or password.")
    token = new_session_token()
    db.add(LoginSession(player_id=player.id, token_hash=hash_token(token)))
    db.commit()
    return {"message": "Login successful!", "token": token, "player": player_summary(player)}

@app.post("/logout")
def logout(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)):
    if credentials:
        session = db.scalar(select(LoginSession).where(LoginSession.token_hash == hash_token(credentials.credentials)))
        if session:
            db.delete(session)
            db.commit()
    return {"message": "Logged out."}

@app.get("/me")
def me(player: Player = Depends(current_player)):
    return player_summary(player)

@app.get("/shop")
def shop():
    return {"items": ITEMS, "currency": "Tk"}

@app.post("/buy")
def buy(data: TradeInput, player: Player = Depends(current_player), db: Session = Depends(get_db)):
    item = data.item.lower().strip()
    if item not in ITEMS:
        raise HTTPException(status_code=404, detail="Item not found.")
    cost = ITEMS[item]["buy"] * data.quantity
    if player.money < cost:
        raise HTTPException(status_code=400, detail="Not enough money.")
    stock = db.scalar(select(Inventory).where(Inventory.player_id == player.id, Inventory.item_name == item))
    if stock is None:
        raise HTTPException(status_code=404, detail="Inventory item not found.")
    player.money -= cost
    stock.quantity += data.quantity
    db.commit()
    return {"message": f"Bought {data.quantity} {item}(s).", "player": player_summary(player)}

@app.post("/sell")
def sell(data: TradeInput, player: Player = Depends(current_player), db: Session = Depends(get_db)):
    item = data.item.lower().strip()
    if item not in ITEMS:
        raise HTTPException(status_code=404, detail="Item not found.")
    stock = db.scalar(select(Inventory).where(Inventory.player_id == player.id, Inventory.item_name == item))
    if stock is None or stock.quantity < data.quantity:
        raise HTTPException(status_code=400, detail="Not enough stock.")
    revenue = ITEMS[item]["sell"] * data.quantity
    cost = ITEMS[item]["buy"] * data.quantity
    stock.quantity -= data.quantity
    player.money += revenue
    player.total_profit += revenue - cost
    player.items_sold += data.quantity
    db.commit()
    return {"message": f"Sold {data.quantity} {item}(s) to customers.", "revenue": revenue, "profit": revenue - cost, "player": player_summary(player)}

@app.get("/leaderboard")
def leaderboard(db: Session = Depends(get_db)):
    players = db.scalars(select(Player).order_by(Player.total_profit.desc(), Player.money.desc()).limit(20)).all()
    return {"leaderboard": [
        {"rank": index, "username": p.username, "player_id": p.player_id, "total_profit": p.total_profit, "money": p.money, "items_sold": p.items_sold}
        for index, p in enumerate(players, start=1)
    ]}
