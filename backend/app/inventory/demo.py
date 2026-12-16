"""Create a local PostgreSQL demo or simulate a customer purchase for the live walkthrough."""
import argparse
from getpass import getpass
from pathlib import Path
from uuid import UUID, uuid4

from app.auth.passwords import hash_password
from app.auth.store import connect_db
from app.crm.checkout import quote_order
from app.sample_games import GAMES

from .fulfillment import settle_and_allocate

APP = Path(__file__).resolve().parents[1]
DEMO_CUSTOMER = UUID("805aa550-645b-4927-8153-f6f9f45e96a4")
CARCASSONNE = UUID(int=1)
NAMES = (
    "Amina", "Azamat", "Aliya", "Daniel", "Dana", "Kamila", "Arman", "Rauan", "Dina", "Aruna",
    "Timur", "Daniyar", "Malika", "Miras", "Elena", "Adil", "Sofia", "Ruslan", "Irina", "Emir",
)
SUPPLIERS = (
    "Steppe Games", "Nomad Imports", "Tile House", "Cedar Distribution", "Story Box",
    "Puzzle Point", "Rail & Road", "Gem Supply", "Red Deck", "Paper Castle",
    "Quick Play", "Green Team", "Skyline Games", "Trade Route", "Five Colors",
    "Orbit Games", "Cotton Grid", "Market Lane", "Card Studio", "Seven Towers",
)


def initialize(db, password):
    for script in ("crm/local_erp.sql", "auth/schema.sql", "crm/schema.sql", "inventory/schema.sql"):
        db.execute((APP / script).read_text())
    for role in ("employee", "manager"):
        db.execute(
            "INSERT INTO auth_accounts (id, email, display_name, role, password_hash) VALUES (%s,%s,%s,%s,%s)",
            (uuid4(), f"{role}@example.test", role.title(), role, hash_password(password)),
        )
    for i, (name, genre, players, minutes, difficulty, mechanic) in enumerate(GAMES):
        supplier_id = uuid4()
        product_id = UUID(int=i + 1)
        price = 6990 + i * 750
        db.execute(
            "INSERT INTO suppliers (id,name,email,phone,delivery_days) VALUES (%s,%s,%s,%s,%s)",
            (supplier_id, SUPPLIERS[i], f"orders@supplier{i+1}.example", f"+1 202 555 01{i:02}", 2 + i % 8),
        )
        minimum = {"Dixit": 3, "Codenames": 4, "The Crew": 3, "7 Wonders": 3}.get(name, 2)
        db.execute(
            """
            INSERT INTO products (id,name,category,price,min_players,max_players,play_time_minutes,
                                  difficulty,mechanics,supplier_id)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            (product_id, name, genre, price, minimum, players, minutes, difficulty, [mechanic], supplier_id),
        )
        db.execute(
            "INSERT INTO inventory (product_id,stock_quantity,min_stock,target_stock) VALUES (%s,%s,2,8)",
            (product_id, (i + 3) % 12),
        )
        customer_id = uuid4() if i else DEMO_CUSTOMER
        db.execute(
            """
            INSERT INTO auth_accounts (id,email,display_name,role,password_hash,is_active)
            VALUES (%s,%s,%s,'customer',%s,%s)
            """,
            (customer_id, f"guest{i}@example.test" if i else "customer@example.test",
             NAMES[i], hash_password(password) if not i else "", i == 0),
        )
        # Historic sales already reflected in the opening stock.
        order_id = uuid4()
        status = ("paid", "processing", "ready", "paid", "paid")[i] if i < 5 else "completed"
        db.execute(
            """
            INSERT INTO orders (id,customer_id,total_amount,status,payment_status,created_at)
            VALUES (%s,%s,%s,%s,'paid',now() - %s * interval '1 hour')
            """,
            (order_id, customer_id, price, status, i if i < 5 else i * 12),
        )
        db.execute(
            "INSERT INTO order_items (order_id,product_id,quantity,unit_price) VALUES (%s,%s,1,%s)",
            (order_id, product_id, price),
        )


def sell_one(db):
    product = db.execute(
        """
        SELECT p.price FROM products p JOIN auth_accounts a ON a.id = %s
        WHERE a.email = 'customer@example.test' AND p.id = %s AND p.name = 'Carcassonne'
        """,
        (DEMO_CUSTOMER, CARCASSONNE),
    ).fetchone()
    if not product:
        raise SystemExit("Select the database created by the inventory demo.")
    order_id = uuid4()
    db.execute(
        "INSERT INTO orders (id,customer_id,total_amount) VALUES (%s,%s,%s)",
        (order_id, DEMO_CUSTOMER, product["price"]),
    )
    db.execute(
        "INSERT INTO order_items (order_id,product_id,quantity,unit_price) VALUES (%s,%s,1,%s)",
        (order_id, CARCASSONNE, product["price"]),
    )
    quote = quote_order(db, order_id)
    settle_and_allocate(db, order_id, f"demo:{order_id}", quote.total_amount)
    return order_id


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("init", "sale"))
    args = parser.parse_args()
    if args.action == "init":
        password = getpass("Local demo password for the three accounts (12+ characters): ")
        with connect_db() as db:
            initialize(db, password)
        print("Ready: employee@example.test, customer@example.test, manager@example.test")
    else:
        with connect_db() as db:
            order_id = sell_one(db)
        print(f"Paid order {order_id} · 1 × Carcassonne")
