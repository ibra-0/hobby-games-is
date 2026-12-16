"""Local fixture server. Never connects to the team database."""
import json
import sqlite3
from contextlib import closing
from datetime import date, timedelta
from uuid import UUID

from fastapi import FastAPI, Depends
from app.analytics.routes import build_router, catalog

GAMES = [
    ("Carcassonne", "Strategy", 5, 40, "medium", "Tiles"),
    ("Azul", "Strategy", 4, 40, "medium", "Tiles"),
    ("Kingdomino", "Family", 4, 20, "easy", "Tiles"),
    ("Cascadia", "Family", 4, 45, "medium", "Tiles"),
    ("Dixit", "Party", 6, 30, "easy", "Storytelling"),
    ("Codenames", "Party", 8, 20, "easy", "Teams"),
    ("Ticket to Ride", "Family", 5, 60, "medium", "Routes"),
    ("Splendor", "Strategy", 4, 30, "medium", "Collection"),
    ("Uno", "Family", 10, 20, "easy", "Cards"),
    ("Love Letter", "Party", 6, 20, "easy", "Cards"),
    ("Dobble", "Party", 8, 15, "easy", "Speed"),
    ("Pandemic", "Cooperative", 4, 60, "medium", "Teams"),
    ("Wingspan", "Strategy", 5, 75, "hard", "Cards"),
    ("Concordia", "Strategy", 5, 100, "hard", "Routes"),
    ("Hanabi", "Cooperative", 5, 25, "medium", "Cards"),
    ("The Crew", "Cooperative", 5, 20, "medium", "Teams"),
    ("Patchwork", "Strategy", 2, 30, "medium", "Tiles"),
    ("Jaipur", "Strategy", 2, 30, "easy", "Collection"),
    ("Sushi Go", "Family", 5, 15, "easy", "Cards"),
    ("7 Wonders", "Strategy", 7, 35, "medium", "Cards"),
]


def seed(db):
    db.executescript("""
        CREATE TABLE products(id TEXT PRIMARY KEY, name, category, price,
            min_players, max_players, play_time_minutes, difficulty, mechanics JSON);
        CREATE TABLE inventory(product_id TEXT PRIMARY KEY, stock_quantity, min_stock, target_stock);
        CREATE TABLE orders(created_at, total_amount, payment_status, status);
    """)
    for i, (name, genre, players, minutes, difficulty, mechanic) in enumerate(GAMES):
        key = str(UUID(int=i+1))
        minimum = {"Dixit": 3, "Codenames": 4, "The Crew": 3, "7 Wonders": 3}.get(name, 2)
        db.execute("INSERT INTO products VALUES (?,?,?,?,?,?,?,?,?)", (
            key, name, genre, 6990 + i * 750, minimum, players, minutes, difficulty, json.dumps([mechanic])))
        db.execute("INSERT INTO inventory VALUES (?,?,2,8)", (key, (i + 3) % 12))
    for i in range(42):
        day = date.today() - timedelta(days=i % 14)
        db.execute("INSERT INTO orders VALUES (?,?,?,?)", (
            day.isoformat(), 6990 + (i * 7 % 19) * 750, "paid", "completed"))
    db.commit()


sqlite3.register_converter("JSON", json.loads)
fixture = sqlite3.connect("file:bi-demo?mode=memory&cache=shared", uri=True)
seed(fixture)


def demo_db():
    with closing(sqlite3.connect("file:bi-demo?mode=memory&cache=shared", uri=True,
                                 detect_types=sqlite3.PARSE_DECLTYPES, check_same_thread=False)) as db:
        db.row_factory = sqlite3.Row
        yield db


app = FastAPI(title="Hobby Games local demo")
app.include_router(build_router(demo_db, lambda: None))


@app.get("/api/products")
def products(db=Depends(demo_db)):
    return catalog(db)
