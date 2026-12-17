from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.auth.routes import Database, require_customer, require_employee
from app.auth.store import Account

from .checkout import DISCOUNT_PERCENT, PAID_ORDERS

router = APIRouter(prefix="/api", tags=["CRM"])


@router.get("/crm/me")
def profile(account: Annotated[Account, Depends(require_customer)], db: Database, response: Response):
    state = db.execute(
        f"""
        SELECT
            (SELECT count(*) FROM orders WHERE customer_id = %s AND {PAID_ORDERS}) AS paid_count,
            l.customer_id, l.reward_order_id, l.redeemed
        FROM auth_accounts a LEFT JOIN crm_loyalty l ON l.customer_id = a.id
        WHERE a.id = %s
        """,
        (account.id, account.id),
    ).fetchone()
    regular = state["customer_id"] is not None or state["paid_count"] >= 2
    if state["redeemed"]:
        reward_status = "redeemed"
    elif state["reward_order_id"]:
        reward_status = "reserved"
    else:
        reward_status = "available" if regular else "locked"
    response.headers["Cache-Control"] = "no-store"
    return {
        "account": account,
        "paid_order_count": state["paid_count"],
        "customer_group": "regular" if regular else "new",
        "reward": {"percent": DISCOUNT_PERCENT, "status": reward_status},
    }


@router.get("/crm/me/orders")
def purchase_history(account: Annotated[Account, Depends(require_customer)], db: Database, response: Response):
    orders = db.execute(
        f"""
        SELECT o.id, o.created_at, o.status, o.total_amount,
               COALESCE(q.discount_amount, 0) AS discount_amount
        FROM orders o LEFT JOIN crm_checkout_quotes q ON q.order_id = o.id
        WHERE o.customer_id = %s AND {PAID_ORDERS}
        ORDER BY o.created_at DESC, o.id
        """,
        (account.id,),
    ).fetchall()
    response.headers["Cache-Control"] = "no-store"
    return orders


@router.get("/erp/orders/queue", dependencies=[Depends(require_employee)])
def order_queue(db: Database, response: Response):
    orders = db.execute(
        """
        SELECT o.id, o.created_at, o.status, o.total_amount, a.display_name AS customer_name,
               COALESCE((
                   SELECT jsonb_agg(jsonb_build_object(
                       'product_id', i.product_id, 'name', p.name,
                       'quantity', i.quantity, 'unit_price', i.unit_price
                   ) ORDER BY p.name, i.product_id)
                   FROM order_items i JOIN products p ON p.id = i.product_id
                   WHERE i.order_id = o.id
               ), '[]'::jsonb) AS items
        FROM orders o LEFT JOIN auth_accounts a ON a.id = o.customer_id
        WHERE o.payment_status = 'paid' AND o.status IN ('pending', 'paid', 'processing', 'ready')
        ORDER BY o.created_at, o.id
        """
    ).fetchall()
    response.headers["Cache-Control"] = "no-store"
    return orders
