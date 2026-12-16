"""Transaction hooks for the trusted checkout and ERP services."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from psycopg import Connection

DISCOUNT_PERCENT = 10
PAID_ORDERS = "payment_status = 'paid' AND status <> 'cancelled'"


@dataclass(frozen=True)
class CheckoutQuote:
    subtotal: Decimal
    discount_amount: Decimal

    @property
    def total_amount(self) -> Decimal:
        return self.subtotal - self.discount_amount


class CheckoutConflict(ValueError):
    """The order or payment is incompatible with the requested transition."""


def _lock_customer_order(db: Connection, order_id: UUID):
    owner = db.execute("SELECT customer_id FROM orders WHERE id = %s", (order_id,)).fetchone()
    if owner is None:
        raise CheckoutConflict("Order does not exist.")
    customer_id = owner["customer_id"]
    customer = db.execute(
        "SELECT id FROM auth_accounts WHERE id = %s AND role = 'customer' FOR NO KEY UPDATE",
        (customer_id,),
    ).fetchone()
    if customer is None:
        raise CheckoutConflict("Order must belong to a customer account.")
    order = db.execute(
        """
        SELECT customer_id, status, payment_status, total_amount
        FROM orders WHERE id = %s FOR UPDATE
        """,
        (order_id,),
    ).fetchone()
    if order is None or order["customer_id"] != customer_id:
        raise CheckoutConflict("Order ownership changed.")
    return order


def _qualify(db: Connection, customer_id: UUID) -> None:
    db.execute(
        f"""
        INSERT INTO crm_loyalty (customer_id)
        SELECT %s::uuid WHERE EXISTS (
            SELECT 1 FROM orders WHERE customer_id = %s AND {PAID_ORDERS} OFFSET 1
        )
        ON CONFLICT (customer_id) DO NOTHING
        """,
        (customer_id, customer_id),
    )


def quote_order(db: Connection, order_id: UUID) -> CheckoutQuote:
    """Freeze the ERP subtotal and reserve any available reward before charging."""
    order = _lock_customer_order(db, order_id)
    if order["status"] == "cancelled":
        raise CheckoutConflict("A cancelled order cannot be quoted.")
    existing = db.execute(
        "SELECT subtotal, discount_amount FROM crm_checkout_quotes WHERE order_id = %s",
        (order_id,),
    ).fetchone()
    if existing:
        quote = CheckoutQuote(**existing)
        if order["total_amount"] != quote.total_amount:
            raise CheckoutConflict("Order total changed after checkout.")
        return quote
    if order["payment_status"] == "paid":
        raise CheckoutConflict("A paid order cannot be quoted.")

    customer_id = order["customer_id"]
    _qualify(db, customer_id)
    reward = db.execute(
        "SELECT reward_order_id, redeemed FROM crm_loyalty WHERE customer_id = %s",
        (customer_id,),
    ).fetchone()
    subtotal = Decimal(order["total_amount"])
    discount = Decimal("0.00")
    if reward and not reward["redeemed"] and reward["reward_order_id"] is None:
        discount = (subtotal * DISCOUNT_PERCENT / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    quote = CheckoutQuote(subtotal, discount)
    db.execute(
        "INSERT INTO crm_checkout_quotes VALUES (%s, %s, %s)",
        (order_id, subtotal, discount),
    )
    if discount > 0:
        db.execute(
            "UPDATE crm_loyalty SET reward_order_id = %s WHERE customer_id = %s",
            (order_id, customer_id),
        )
        db.execute("UPDATE orders SET total_amount = %s WHERE id = %s", (quote.total_amount, order_id))
    return quote


def settle_verified_payment(db: Connection, order_id: UUID, payment_id: str, amount: Decimal) -> bool:
    """Apply a provider-verified payment once and qualify or redeem the reward."""
    order = _lock_customer_order(db, order_id)
    if not payment_id or len(payment_id) > 255:
        raise CheckoutConflict("A stable provider payment ID is required.")
    receipt = db.execute(
        """
        SELECT r.payment_id, q.subtotal - q.discount_amount AS total
        FROM crm_payment_receipts r JOIN crm_checkout_quotes q ON q.order_id = r.order_id
        WHERE r.order_id = %s
        """,
        (order_id,),
    ).fetchone()
    if receipt is not None:
        if receipt["payment_id"] != payment_id or receipt["total"] != amount:
            raise CheckoutConflict("Order was settled with a different payment ID or amount.")
        return False
    if amount != order["total_amount"]:
        raise CheckoutConflict("Payment amount does not match the order total.")
    if order["payment_status"] == "paid":
        return False
    if order["status"] == "cancelled":
        raise CheckoutConflict("Payment cannot be applied to a cancelled order.")
    quote = db.execute(
        "SELECT subtotal - discount_amount AS total FROM crm_checkout_quotes WHERE order_id = %s",
        (order_id,),
    ).fetchone()
    if quote is None or quote["total"] != amount:
        raise CheckoutConflict("Payment requires a matching checkout quote.")

    receipt = db.execute(
        """
        INSERT INTO crm_payment_receipts (payment_id, order_id) VALUES (%s, %s)
        ON CONFLICT (payment_id) DO NOTHING RETURNING order_id
        """,
        (payment_id, order_id),
    ).fetchone()
    if receipt is None:
        raise CheckoutConflict("Payment ID is already assigned to an order.")
    db.execute("UPDATE orders SET payment_status = 'paid' WHERE id = %s", (order_id,))
    db.execute("UPDATE crm_loyalty SET redeemed = true WHERE reward_order_id = %s", (order_id,))
    _qualify(db, order["customer_id"])
    return True


def cancel_unpaid_order(db: Connection, order_id: UUID) -> None:
    """Cancel the order and release its reward reservation in the same transaction."""
    order = _lock_customer_order(db, order_id)
    if order["payment_status"] == "paid":
        raise CheckoutConflict("A paid order requires the ERP refund workflow.")
    db.execute("UPDATE orders SET status = 'cancelled' WHERE id = %s", (order_id,))
    db.execute(
        "UPDATE crm_loyalty SET reward_order_id = NULL WHERE reward_order_id = %s AND NOT redeemed",
        (order_id,),
    )
