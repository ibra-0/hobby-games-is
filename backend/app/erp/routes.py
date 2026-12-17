"""Customer checkout and order tracking using the shared PostgreSQL database."""
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.auth.routes import Database, require_customer
from app.auth.store import Account
from app.crm.checkout import CheckoutConflict, cancel_unpaid_order, quote_order
from app.inventory.fulfillment import settle_and_allocate


def no_cache(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(prefix="/api/orders", tags=["ERP checkout"], dependencies=[Depends(no_cache)])
Customer = Annotated[Account, Depends(require_customer)]
MAX_ORDER_TOTAL = Decimal("999999999999.99")


class CartLine(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: UUID
    quantity: int = Field(strict=True, gt=0, le=2_147_483_647)


class CartOrder(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    items: list[CartLine] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def unique_products(self):
        if len({item.product_id for item in self.items}) != len(self.items):
            raise ValueError("Include each game once with its total quantity.")
        return self


ORDER_DETAILS = """
    SELECT o.id, o.created_at, o.status, o.payment_status,
           CAST(o.total_amount AS double precision) AS total_amount,
           CAST(COALESCE(q.discount_amount, 0) AS double precision) AS discount_amount,
           COALESCE((
               SELECT jsonb_agg(jsonb_build_object(
                   'product_id', i.product_id, 'name', p.name,
                   'quantity', i.quantity, 'unit_price', i.unit_price
               ) ORDER BY p.name, i.product_id)
               FROM order_items i JOIN products p ON p.id = i.product_id
               WHERE i.order_id = o.id
           ), '[]'::jsonb) AS items
    FROM orders o LEFT JOIN crm_checkout_quotes q ON q.order_id = o.id
    WHERE o.customer_id = %s
"""


def find_order(db, customer_id: UUID, order_id: UUID):
    return db.execute(ORDER_DETAILS + " AND o.id = %s", (customer_id, order_id)).fetchone()


def own_order(db, customer_id: UUID, order_id: UUID):
    order = find_order(db, customer_id, order_id)
    if order is None:
        raise HTTPException(404, "Order not found.")
    return order


@router.get("")
def order_history(account: Customer, db: Database):
    return db.execute(ORDER_DETAILS + " ORDER BY o.created_at DESC, o.id DESC", (account.id,)).fetchall()


@router.get("/{order_id}")
def order_details(order_id: UUID, account: Customer, db: Database):
    return own_order(db, account.id, order_id)


@router.post("", status_code=201)
def create_order(cart: CartOrder, account: Customer, db: Database):
    # Serialize duplicate submissions for this customer using the CRM lock order.
    db.execute("SELECT id FROM auth_accounts WHERE id = %s FOR NO KEY UPDATE", (account.id,))
    existing = find_order(db, account.id, cart.id)
    quantities = {str(item.product_id): item.quantity for item in cart.items}
    if existing is not None:
        if {item["product_id"]: item["quantity"] for item in existing["items"]} != quantities:
            raise HTTPException(409, "This checkout reference already belongs to a different cart.")
        return existing

    product_ids = [item.product_id for item in cart.items]
    stock = db.execute(
        """
        SELECT p.id, p.name, p.price, i.stock_quantity
        FROM products p JOIN inventory i ON i.product_id = p.id
        WHERE p.id = ANY(%s)
        """,
        (product_ids,),
    ).fetchall()
    if len(stock) != len(product_ids):
        raise HTTPException(409, "A game in your cart is unavailable. Refresh the catalog and try again.")

    subtotal = Decimal(0)
    for game in stock:
        quantity = quantities[str(game["id"])]
        if quantity > game["stock_quantity"]:
            raise HTTPException(409, f"Only {game['stock_quantity']} copies of {game['name']} are in stock.")
        subtotal += game["price"] * quantity
    if subtotal > MAX_ORDER_TOTAL:
        raise HTTPException(422, "Order total exceeds the supported amount.")

    inserted = db.execute(
        "INSERT INTO orders (id, customer_id, total_amount) VALUES (%s, %s, %s) ON CONFLICT (id) DO NOTHING",
        (cart.id, account.id, subtotal),
    ).rowcount
    if inserted == 0:
        raise HTTPException(409, "This checkout reference is unavailable.")
    with db.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (%s, %s, %s, %s)",
            [(cart.id, game["id"], quantities[str(game["id"])], game["price"]) for game in stock],
        )
    order = own_order(db, account.id, cart.id)
    db.commit()
    return order


@router.post("/{order_id}/pay")
def pay_order(order_id: UUID, account: Customer, db: Database):
    order = own_order(db, account.id, order_id)
    if order["payment_status"] == "paid" and order["status"] != "cancelled":
        return order
    if order["status"] != "pending" or order["payment_status"] not in {"pending", "failed"}:
        raise HTTPException(409, "Only orders awaiting payment can be paid.")

    try:
        # The classroom payment simulator completes the quote and allocation in one transaction.
        quote = quote_order(db, order_id)
        settle_and_allocate(db, order_id, f"test-checkout:{order_id}", quote.total_amount)
    except CheckoutConflict as exc:
        db.rollback()
        raise HTTPException(409, str(exc)) from exc
    order = own_order(db, account.id, order_id)
    db.commit()
    return order


@router.post("/{order_id}/cancel")
def cancel_order(order_id: UUID, account: Customer, db: Database):
    order = own_order(db, account.id, order_id)
    if order["status"] == "cancelled":
        return order
    if order["status"] != "pending" or order["payment_status"] not in {"pending", "failed"}:
        raise HTTPException(409, "Only orders awaiting payment can be cancelled.")
    try:
        cancel_unpaid_order(db, order_id)
    except CheckoutConflict as exc:
        db.rollback()
        raise HTTPException(409, str(exc)) from exc
    order = own_order(db, account.id, order_id)
    db.commit()
    return order
