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
