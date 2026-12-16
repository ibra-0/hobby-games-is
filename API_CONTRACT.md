# BI and recommendation endpoints

From the shared FastAPI application in backend, register the router once. The team auth module supplies require_manager, a dependency that verifies the bearer token and rejects users without the manager role. Supply DATABASE_URL through the server environment.

```python
from app.analytics.routes import build_router, postgres_db

app.include_router(build_router(postgres_db, require_manager))
```

The router reads PostgreSQL in a consistent read-only transaction. The demo server is a separate entry point and should never be mounted in the shared application. Keep the existing ERP products endpoint. Mount Dashboard in the manager area and GameFinder in the shop, passing accessToken and the shop's onSelectGame(id) callback to open a product. Import the feature styles with the shared application.

## GET /api/dashboard

Manager only. The sums use orders.total_amount in KZT after discounts, with payment_status = paid and status other than cancelled. Daily totals use created_at (timestamptz, Almaty time) for the latest 14 dates with sales. Each product has one inventory row. The threshold is inclusive. Example response for one sale:

```json
{
  "total_revenue": 12990,
  "total_paid_orders": 1,
  "average_order_value": 12990,
  "low_stock_products": 1,
  "sales": [{"date":"2026-12-16","revenue":12990}],
  "low_stock": [{"name":"Azul","stock_quantity":2,"min_stock":2,"target_stock":8}]
}
```

## POST /api/recommendations

The shop supplies GET /api/products as an array with id (UUID), name, category, price and stock_quantity. The optional favorite_id comes from that list.

```json
{"players":4,"max_minutes":45,"budget":15000,"difficulty":null,"favorite_id":null}
```

Players and minutes are positive integers. Budget is nonnegative. Difficulty is null, easy, medium or hard. Invalid inputs return 422. A valid search returns zero to three games with the catalog fields plus min_players, max_players, play_time_minutes, difficulty, mechanics and reason.

The service excludes the favorite, sold-out games and games outside the requested constraints. It uses scikit-learn DictVectorizer and cosine similarity over category, difficulty and mechanics (PostgreSQL text array). Without a favorite it compares time use, player capacity and savings to the requested profile. Ties favor lower prices, then alphabetical order. An empty list lets the shop suggest relaxing the limits.

## Authentication and CRM

The shared entry point is `app.crm.integration:app`. It mounts the authentication and CRM routers alongside the existing BI router. If the team uses another shared FastAPI entry point, include `app.auth.routes.router` and `app.crm.routes.router` there, and pass `app.auth.routes.require_manager` into `app.analytics.routes.build_router`. Register only one handler per route.

All protected requests use `Authorization: Bearer <access_token>`. Missing, invalid, expired and revoked tokens return 401. Authenticated accounts with the wrong role receive 403. The roles are distinct. The API reads the account's current role on each protected request.

| Method and path | Access | Request and response |
| --- | --- | --- |
| `POST /api/auth/login` | Public | JSON with `email` and `password`. Returns `access_token`, `token_type` (bearer) and `account`. Invalid credentials return 401. Malformed input returns 422. |
| `GET /api/auth/me` | All roles | Returns the current `account`. |
| `POST /api/auth/logout` | Session holder | Revokes the presented session and returns 204. Retrying returns 204. |
| `GET /api/crm/me` | Customer | Returns `account`, `paid_order_count`, `customer_group` (`new` or `regular`) and `reward` with `percent` and `status`. |
| `GET /api/crm/me/orders` | Customer | Returns the signed-in customer's paid, non-cancelled orders, newest first. Each row includes `id`, `created_at`, `status`, `total_amount` and `discount_amount`. |
| `GET /api/erp/orders/queue` | Employee | Returns paid orders in ERP `pending` or `processing` status, oldest first. Each row includes `id`, `created_at`, `status` and `total_amount`. |
| `GET /api/dashboard` | Manager | Returns the existing BI payload described above. |

An `account` has `id` (UUID), `email`, `display_name` and `role` (`customer`, `employee` or `manager`). The API derives customer ownership from the authenticated account UUID. Order IDs are UUIDs, dates are ISO 8601 timestamps, and amounts are JSON numbers in KZT. The ERP's final charge is the amount used in purchase history and BI. The SPA holds the bearer token in memory and asks the user to sign in again after a full page reload. Sessions expire after eight hours. In the deployed environment, serve the SPA and API over HTTPS, rate-limit the login endpoint at ingress and periodically delete expired rows from `auth_sessions`.

### ERP schema and promotion

Apply `backend/app/auth/schema.sql` and `backend/app/crm/schema.sql` once through the shared database migration process. The CRM migration expects the existing ERP `orders` table to provide `id uuid` as its primary key, `customer_id uuid`, `created_at timestamptz`, `total_amount numeric` (two decimal places), and non-null `payment_status` and `status`. Match existing ERP customer IDs when provisioning customer accounts. Orders without a linked customer are excluded from customer profiles and history. Imported paid orders with a linked customer count toward qualification.

Promotion assumption pending team confirmation. Two distinct paid, non-cancelled orders qualify a customer for the regular group and a **single 10% discount on the next eligible order**. The reward status is `locked`, `available`, `reserved` or `redeemed`. Eligibility is determined at quote creation. A positive discount rounded to two decimal places reserves the reward for one order. An existing quote keeps its original total and other orders priced while the reward is reserved use their normal price. An unpaid cancellation releases the reservation for the next eligible quote. After a successful redemption, refunds do not reissue the reward.

### Checkout integration

Trusted server-side checkout code calls the functions in `app.crm.checkout` using a psycopg connection with `dict_row` and an explicit read-committed transaction. The checkout service authenticates the customer and checks ownership before quoting a customer-requested order. These functions take locks in customer-then-order order. The caller should invoke them before separately locking or mutating an existing order.

1. Save a pending ERP order with its authoritative subtotal in `total_amount`. Call `quote_order(db, order_id)` and commit the stored quote before initiating payment. Charge the returned `total_amount` in KZT. Send the order ID as the payment provider's checkout reference. Repeating the quote for that order returns the same subtotal, discount and total.
2. Verify payment authenticity, the order binding, successful capture and KZT currency through the payment provider. Pass the order UUID, the stable provider payment identifier (namespaced by provider and merchant), and the captured `Decimal` amount to `settle_verified_payment(db, order_id, payment_id, amount)`. Only when it returns true should ERP run its stock and fulfillment updates in the same transaction. The same payment retry returns false. An incorrect amount, conflicting payment ID or invalid order transition raises `CheckoutConflict`. Roll back the transaction on failure. The checkout layer still owns provider-side charge idempotency and refund handling.
3. For an unpaid cancellation or expired checkout, call `cancel_unpaid_order(db, order_id)` in the ERP cancellation transaction to release the reward. Quote and payment changes stay atomic with their corresponding order changes.

This branch contains the BI and recommendation code but has no checkout, payment-provider or ERP implementation to patch. The transaction hooks and SQL contract are the handoff for those modules. The application exposes a read-only processing queue and does not accept payment notifications from clients.
