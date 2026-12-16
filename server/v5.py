import random
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from .database import get_db
from .models import Inventory, Player
from .main_types import current_player_dependency

router = APIRouter(tags=["V5 - Customer Simulation"])

PRICES = {
    "water": (15, 22), "cookie": (20, 30), "milk": (45, 60),
    "rice": (55, 72), "egg": (10, 14), "oil": (120, 150),
}

@router.post("/v5/customers/visit")
def customer_visit(
    player: Player = Depends(current_player_dependency),
    db: Session = Depends(get_db),
):
    """Simulate one customer visit. The server chooses an item and quantity."""
    available = db.scalars(
        select(Inventory).where(Inventory.player_id == player.id, Inventory.quantity > 0)
    ).all()
    if not available:
        return {
            "event": "customer_left",
            "message": "A customer visited, but your shelves are empty.",
            "player_money": player.money,
        }

    stock = random.choice(available)
    quantity = random.randint(1, min(3, stock.quantity))
    buy_price, sell_price = PRICES[stock.item_name]
    revenue = sell_price * quantity
    profit = (sell_price - buy_price) * quantity

    stock.quantity -= quantity
    player.money += revenue
    player.total_profit += profit
    player.items_sold += quantity
    db.commit()

    return {
        "event": "sale",
        "message": f"A customer bought {quantity} {stock.item_name}(s)!",
        "item": stock.item_name,
        "quantity": quantity,
        "revenue": revenue,
        "profit": profit,
        "remaining_stock": stock.quantity,
        "player_money": player.money,
    }

@router.post("/v5/customers/visit-many")
def customer_rush(
    count: int = 5,
    player: Player = Depends(current_player_dependency),
    db: Session = Depends(get_db),
):
    """Simulate a short rush of up to 20 customer visits."""
    if count < 1 or count > 20:
        raise HTTPException(status_code=400, detail="Customer count must be between 1 and 20.")
    events = []
    for _ in range(count):
        available = db.scalars(
            select(Inventory).where(Inventory.player_id == player.id, Inventory.quantity > 0)
        ).all()
        # Filter current in-memory quantities too: earlier customers in this
        # same rush may already have emptied a product's stock.
        available = [item for item in available if item.quantity > 0]
        if not available:
            events.append({"event": "customer_left", "message": "Customer left: no stock."})
            continue
        stock = random.choice(available)
        quantity = random.randint(1, min(3, stock.quantity))
        buy_price, sell_price = PRICES[stock.item_name]
        revenue = sell_price * quantity
        profit = (sell_price - buy_price) * quantity
        stock.quantity -= quantity
        player.money += revenue
        player.total_profit += profit
        player.items_sold += quantity
        events.append({
            "event": "sale", "item": stock.item_name, "quantity": quantity,
            "revenue": revenue, "profit": profit,
        })
    db.commit()
    return {
        "customers": count,
        "events": events,
        "player_money": player.money,
        "total_profit": player.total_profit,
        "items_sold": player.items_sold,
    }
