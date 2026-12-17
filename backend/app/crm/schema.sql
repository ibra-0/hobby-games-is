CREATE TABLE crm_checkout_quotes (
    order_id uuid PRIMARY KEY REFERENCES orders (id),
    subtotal numeric(14, 2) NOT NULL CHECK (subtotal >= 0),
    discount_amount numeric(14, 2) NOT NULL CHECK (discount_amount BETWEEN 0 AND subtotal)
);

CREATE TABLE crm_loyalty (
    customer_id uuid PRIMARY KEY REFERENCES auth_accounts (id),
    -- Legacy promotion fields. Regular customer discounts only check membership.
    reward_order_id uuid UNIQUE REFERENCES crm_checkout_quotes (order_id),
    redeemed boolean NOT NULL DEFAULT false,
    CHECK (NOT redeemed OR reward_order_id IS NOT NULL)
);

CREATE TABLE crm_payment_receipts (
    payment_id text PRIMARY KEY,
    order_id uuid NOT NULL UNIQUE REFERENCES crm_checkout_quotes (order_id)
);

CREATE INDEX crm_paid_orders_customer ON orders (customer_id, created_at DESC, id)
    WHERE payment_status = 'paid' AND status <> 'cancelled';
