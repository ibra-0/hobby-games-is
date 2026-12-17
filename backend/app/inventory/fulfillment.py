"""Checkout integration. The caller commits the payment and stock changes together."""
from decimal import Decimal
from uuid import UUID

from psycopg import Connection

from app.crm.checkout import CheckoutConflict, settle_verified_payment


def settle_and_allocate(db: Connection, order_id: UUID, payment_id: str, amount: Decimal) -> bool:
    """Allocate each paid line once, rolling back the receipt on any shortage."""
    with db.transaction():
        if not settle_verified_payment(db, order_id, payment_id, amount):
            return False
        lines = db.execute(
            """
            SELECT product_id, SUM(quantity) AS quantity FROM order_items
            WHERE order_id = %s GROUP BY product_id ORDER BY product_id
            """,
            (order_id,),
        ).fetchall()
        if not lines:
            raise CheckoutConflict("Add at least one game before payment.")
        # Lock products in a stable order across concurrent multi-game checkouts.
        for line in lines:
            updated = db.execute(
                """
                UPDATE inventory SET stock_quantity = stock_quantity - %(quantity)s, updated_at = now()
                WHERE product_id = %(product_id)s AND stock_quantity >= %(quantity)s
                """,
                line,
            )
            if updated.rowcount != 1:
                raise CheckoutConflict("Insufficient stock for this order.")
        db.execute("UPDATE orders SET status = 'paid', updated_at = now() WHERE id = %s", (order_id,))
        return True
