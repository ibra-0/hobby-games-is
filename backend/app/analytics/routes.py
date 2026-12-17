from fastapi import APIRouter, Depends
from app.recommendations.engine import Preferences, recommend


def catalog(db, product_id=None):
    query = """
        SELECT p.id, p.name, p.category, CAST(p.price AS double precision) AS price,
               p.min_players, p.max_players,
               p.play_time_minutes, p.difficulty, p.mechanics, i.stock_quantity
        FROM products p JOIN inventory i ON i.product_id = p.id
    """
    if product_id is None:
        rows = db.execute(query + " ORDER BY p.name, p.id")
    else:
        rows = db.execute(query + " WHERE p.id = %s", (product_id,))
    return [dict(row) for row in rows]


def dashboard(db):
    paid = "payment_status = 'paid' AND status <> 'cancelled'"
    totals = db.execute(f"""
        SELECT COALESCE(SUM(total_amount), 0) AS total_revenue,
               COUNT(*) AS total_paid_orders,
               COALESCE(AVG(total_amount), 0) AS average_order_value
        FROM orders WHERE {paid}
    """).fetchone()
    sales = db.execute(f"""
        SELECT DATE(created_at) AS date, SUM(total_amount) AS revenue
        FROM orders WHERE {paid} GROUP BY DATE(created_at)
        ORDER BY DATE(created_at) DESC LIMIT 14
    """).fetchall()
    low = db.execute("""
        SELECT p.name, i.stock_quantity, i.min_stock, i.target_stock,
               COALESCE(b.quantity, 0) AS incoming_quantity
        FROM inventory i JOIN products p ON p.id = i.product_id
        LEFT JOIN stock_purchases b ON b.product_id = i.product_id AND b.received_at IS NULL
        WHERE i.stock_quantity <= i.min_stock ORDER BY i.stock_quantity, p.name
    """).fetchall()
    return {
        "total_revenue": float(totals["total_revenue"]),
        "total_paid_orders": totals["total_paid_orders"],
        "average_order_value": float(round(totals["average_order_value"], 2)),
        "low_stock_products": len(low),
        "sales": [dict(row) for row in reversed(sales)],
        "low_stock": [dict(row) for row in low],
    }


def build_router(get_db, require_manager):
    router = APIRouter(prefix="/api")

    @router.get("/dashboard", dependencies=[Depends(require_manager)])
    def metrics(db=Depends(get_db)):
        return dashboard(db)

    @router.post("/recommendations")
    def recommendations(request: Preferences, db=Depends(get_db)):
        return recommend(catalog(db), request)

    return router


def postgres_db():
    import os
    import psycopg
    from psycopg.rows import dict_row

    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row) as db:
        db.execute("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY")
        db.execute("SET LOCAL TIME ZONE 'Asia/Almaty'")
        yield db
