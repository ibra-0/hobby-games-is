-- Minimal ERP tables for an empty local database and integration tests.
CREATE TABLE orders (
    id uuid PRIMARY KEY,
    customer_id uuid,
    created_at timestamptz NOT NULL DEFAULT now(),
    total_amount numeric(14, 2) NOT NULL CHECK (total_amount >= 0),
    payment_status text NOT NULL DEFAULT 'pending',
    status text NOT NULL DEFAULT 'pending'
);

CREATE TABLE products (
    id uuid PRIMARY KEY,
    name text NOT NULL,
    category text NOT NULL,
    price numeric(14, 2) NOT NULL,
    min_players integer NOT NULL,
    max_players integer NOT NULL,
    play_time_minutes integer NOT NULL,
    difficulty text NOT NULL,
    mechanics text[] NOT NULL
);

CREATE TABLE inventory (
    product_id uuid PRIMARY KEY REFERENCES products (id),
    stock_quantity integer NOT NULL,
    min_stock integer NOT NULL,
    target_stock integer NOT NULL
);
