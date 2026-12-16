"""Staff operations on the shared ERP database."""
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from app.auth.routes import Database, require_employee


def no_cache(response: Response):
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(
    prefix="/api",
    tags=["Staff operations"],
    dependencies=[Depends(require_employee), Depends(no_cache)],
)


class OrderUpdate(BaseModel):
    status: Literal["processing", "ready", "completed"]


class Reorder(BaseModel):
    product_id: UUID
    quantity: int = Field(strict=True, gt=0, le=2_147_483_647)


# CRM payments can leave an already paid order at the initial pending stage.
NEXT_STATUS = {
    "pending": "processing",
    "paid": "processing",
    "processing": "ready",
    "ready": "completed",
}


@router.patch("/orders/{order_id}/status")
def advance_order(order_id: UUID, change: OrderUpdate, db: Database):
    order = db.execute(
        "SELECT id, status, payment_status FROM orders WHERE id = %s FOR UPDATE",
        (order_id,),
    ).fetchone()
    if not order:
        raise HTTPException(404, "Order not found.")
    if order["payment_status"] != "paid":
        raise HTTPException(409, "Only paid orders can be fulfilled.")
    if order["status"] == change.status:
        return {"id": order_id, "status": change.status}
    if NEXT_STATUS.get(order["status"]) != change.status:
        raise HTTPException(409, "Order status changed. Refresh the queue and try again.")
    result = db.execute(
        "UPDATE orders SET status = %s, updated_at = now() WHERE id = %s RETURNING id, status",
        (change.status, order_id),
    ).fetchone()
    db.commit()
    return result


@router.get("/suppliers")
def suppliers(db: Database):
    return db.execute("""
        SELECT s.id, s.name, s.email, s.phone, s.delivery_days, COUNT(p.id) AS product_count
        FROM suppliers s LEFT JOIN products p ON p.supplier_id = s.id
        GROUP BY s.id ORDER BY s.name, s.id
    """).fetchall()


# Both the read endpoints and purchase validation use the same reorder rule.
STOCK = """
    SELECT i.product_id, p.name, i.stock_quantity, i.min_stock, i.target_stock,
           s.id AS supplier_id, s.name AS supplier_name, s.delivery_days,
           i.stock_quantity <= i.min_stock AS low_stock,
           b.id AS purchase_id, COALESCE(b.quantity, 0) AS incoming_quantity,
           CASE WHEN i.stock_quantity <= i.min_stock AND b.id IS NULL
                THEN GREATEST(i.target_stock - i.stock_quantity, 0)
                ELSE 0 END AS reorder_quantity
    FROM inventory i JOIN products p ON p.id = i.product_id
    LEFT JOIN stock_purchases b ON b.product_id = i.product_id AND b.received_at IS NULL
    LEFT JOIN suppliers s ON s.id = COALESCE(b.supplier_id, p.supplier_id)
"""


def stock_rows(db, condition=""):
    return db.execute(
        STOCK + condition + " ORDER BY low_stock DESC, i.stock_quantity, p.name, i.product_id"
    ).fetchall()


@router.get("/inventory")
def inventory(db: Database):
    return stock_rows(db)


@router.get("/inventory/low-stock")
def low_stock(db: Database):
    return stock_rows(db, " WHERE i.stock_quantity <= i.min_stock")


@router.get("/inventory/reorder")
def suggestions(db: Database):
    return stock_rows(db, """
        WHERE i.stock_quantity <= i.min_stock AND b.id IS NULL
          AND i.target_stock > i.stock_quantity
    """)


@router.post("/inventory/reorder", status_code=201)
def record_purchase(request: Reorder, db: Database):
    row = db.execute(
        STOCK + " WHERE i.product_id = %s FOR UPDATE OF i, p",
        (request.product_id,),
    ).fetchone()
    if not row:
        raise HTTPException(404, "Stock record not found.")
    if not row["supplier_id"]:
        raise HTTPException(409, "Assign a supplier before recording a purchase.")
    if request.quantity != row["reorder_quantity"]:
        raise HTTPException(409, "The suggested quantity changed. Refresh inventory.")
    purchase = db.execute(
        """
        INSERT INTO stock_purchases (product_id, supplier_id, quantity)
        VALUES (%s, %s, %s)
        ON CONFLICT (product_id) WHERE received_at IS NULL DO NOTHING
        RETURNING id, product_id, supplier_id, quantity, created_at
        """,
        (request.product_id, row["supplier_id"], request.quantity),
    ).fetchone()
    if not purchase:
        raise HTTPException(409, "A purchase is already in transit. Refresh inventory.")
    db.commit()
    return purchase


@router.post("/inventory/reorder/{purchase_id}/receive")
def receive_purchase(purchase_id: UUID, db: Database):
    purchase = db.execute(
        "SELECT product_id, quantity, received_at FROM stock_purchases WHERE id = %s FOR UPDATE",
        (purchase_id,),
    ).fetchone()
    if not purchase:
        raise HTTPException(404, "Purchase not found.")
    if purchase["received_at"] is None:
        db.execute(
            """
            UPDATE inventory SET stock_quantity = stock_quantity + %s, updated_at = now()
            WHERE product_id = %s
            """,
            (purchase["quantity"], purchase["product_id"]),
        )
        purchase = db.execute(
            """
            UPDATE stock_purchases SET received_at = now() WHERE id = %s
            RETURNING product_id, quantity, received_at
            """,
            (purchase_id,),
        ).fetchone()
        db.commit()
    return {"id": purchase_id, **purchase}
