# Hobby Games Kazakhstan · BI and game recommendations

Razyyev Ibrakhim · BIS final project · feature/bi-ai

Run the standalone BI fixture with Python 3.11 and Node 22.12+ in two terminals from the repository root. For the authenticated frontend and manager dashboard, use the shared API under [Authentication and CRM](#authentication-and-crm).

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements-bi.txt
cd backend
python -m uvicorn demo:app --host 127.0.0.1 --port 8001
```

```sh
cd frontend
npm ci
npm run dev
```

Open the local URL printed by Vite and choose Game finder. The standalone fixture uses 20 sample games, 20 stock rows and 42 fictional paid orders in memory. Restarting the API restores the fixture. Keep the fixture server on localhost.

## What to demonstrate

1. Enter four players, 45 minutes, ₸15,000 and Carcassonne as the favorite. Azul ranks first because of its shared tile mechanic, strategy category and difficulty. Reduce the budget to ₸1 to check the empty state.
2. With the shared API and ERP data, sign in as a manager and open the dashboard. Use the daily bars to choose when to promote games and the low-stock table to plan purchases. The four cards use the entire order history and current stock.
3. After connecting checkout, buy one Carcassonne from an initial stock of three with a threshold of two. Refresh the dashboard. Paid orders increase by one, revenue increases by the final charge, the average updates and Carcassonne appears in low stock.

Run `python -m unittest -v test_bi` from backend with the environment activated. This simulates the sale and checks the API. Run `npm run build` from frontend to check TypeScript and create the production bundle.

See [API and integration](API_CONTRACT.md) for the shared application setup.

## Authentication and CRM

Yeerhanati Bahetikailaide · `feature/crm-auth`

Use the shared API for the React login and all role-specific pages. Install the Python and frontend dependencies with the commands above. Point `DATABASE_URL` at PostgreSQL. For a **new, empty local database**, run these commands from the repository root.

```sh
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 --single-transaction \
  -f backend/app/crm/local_erp.sql \
  -f backend/app/auth/schema.sql \
  -f backend/app/crm/schema.sql
cd backend
python -m app.auth.provision customer customer@example.test "Demo Customer"
python -m app.auth.provision employee employee@example.test "Demo Employee"
python -m app.auth.provision manager manager@example.test "Demo Manager"
python -m uvicorn app.crm.integration:app --host 127.0.0.1 --port 8001
```

Each provisioning command prompts for a password. Use `--id` with the customer's ERP UUID to associate existing orders. For an existing shared ERP database, use its schema and apply only the authentication and CRM migrations as described in the [API contract](API_CONTRACT.md#erp-schema-and-promotion). Run `npm run dev` from `frontend` in a separate terminal. The SQLite BI fixture is available independently for its original API tests.

Run `python -m unittest -v test_crm_auth test_bi` from `backend`. Set `CRM_TEST_DATABASE_URL` to a PostgreSQL test database with permission to create schemas to enable the CRM suite. The suite creates and removes an isolated schema. Run `npm run build` in `frontend` to check TypeScript and bundle the app.

See the [authentication endpoints and checkout contract](API_CONTRACT.md#authentication-and-crm) for role permissions and the promotion rules.
