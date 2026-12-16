# Hobby Games Kazakhstan

## Staff workspace

Uralbayev Almat · `feature/supply-chain`

Use Python 3.11 or 3.12, Node 22.12+ and a running PostgreSQL server. These commands assume a local PostgreSQL user with permission to create a new database. Start in the repository root. Skip database creation and initialization on subsequent launches.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-bi.txt
createdb hobby_staff_demo
export DATABASE_URL=postgresql:///hobby_staff_demo
cd backend
python -m app.inventory.demo init
python -m uvicorn app.crm.integration:app --host 127.0.0.1 --port 8127
```

Choose a local demo password of at least 12 characters when prompted. Initialization creates the tables and sample data in an empty database, including 20 games, 20 suppliers, 20 stock records, 20 customer accounts and 20 historical orders with line items. In another terminal, start the web app from the repository root.

```sh
cd frontend
npm ci
HOBBY_API_TARGET=http://127.0.0.1:8127 npm run dev
```

Open the URL printed by Vite and sign in as `employee@example.test`. Use separate browser tabs for `manager@example.test` and `customer@example.test` with the same local demo password. The CRM uses the role name `employee` for staff.

### Live walkthrough

1. In **Inventory**, find Carcassonne with 3 boxes in stock. In **Suppliers**, Steppe Games has a two-day lead time.
2. Simulate one paid order in a third terminal from the repository root. Each invocation represents a new purchase.

   ```sh
   cd backend
   DATABASE_URL=postgresql:///hobby_staff_demo ../.venv/bin/python -m app.inventory.demo sale
   ```

3. Refresh **Orders** and search by the last eight characters of the printed order ID. Select **Start packing**, then **Mark ready**. Refresh the customer's purchase history to see `ready`. Select **Mark picked up** to remove the order from the active queue.
4. Refresh **Manager dashboard**. The first sale adds ₸6,990 to revenue. The remaining 2 boxes trigger the alert. In **Inventory**, check **Low stock only** and record the suggested 6 boxes. This records an incoming shipment locally. The manager sees the shipment after refresh. **Receive stock** adds the boxes once, bringing stock to 8 and clearing the alert.

The demo sale calls the shared payment and stock functions. The separate storefront branch still uses browser storage. Its checkout will need the [ERP integration](API_CONTRACT.md#staff-operations) to feed this queue.

### Slide 3 · Proposed rollout for one store

| Months | Work and training | Estimated cost |
| --- | --- | ---: |
| 1–3 | Check opening stock, map suppliers and configure access | ₸300,000 |
| 4–6 | Pilot pickup orders and train two shifts on packing and handover | ₸450,000 |
| 7–9 | Introduce stock alerts and practise recording and receiving deliveries | ₸250,000 |
| 10–12 | Train managers on KPI reviews and compare stockouts and pickup times with the pilot | ₸200,000 |

The illustrative first-year budget is ₸1,200,000, including staff training. These estimates are for the classroom scenario.

## BI and game recommendations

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
  -f backend/app/crm/schema.sql \
  -f backend/app/inventory/schema.sql
cd backend
python -m app.auth.provision customer customer@example.test "Demo Customer"
python -m app.auth.provision employee employee@example.test "Demo Employee"
python -m app.auth.provision manager manager@example.test "Demo Manager"
python -m uvicorn app.crm.integration:app --host 127.0.0.1 --port 8001
```

Each provisioning command prompts for a password. Use `--id` with the customer's ERP UUID to associate existing orders. For an existing shared ERP database, apply the missing authentication, CRM and inventory migrations as described in the [API contract](API_CONTRACT.md#staff-operations). Run `npm run dev` from `frontend` in a separate terminal. The SQLite BI fixture is available independently for its original API tests.

Run `python -m unittest -v test_crm_auth test_bi` from `backend`. Set `CRM_TEST_DATABASE_URL` to a PostgreSQL test database with permission to create schemas to enable the CRM suite. The suite creates and removes an isolated schema. Run `npm run build` in `frontend` to check TypeScript and bundle the app.

See the [authentication endpoints and checkout contract](API_CONTRACT.md#authentication-and-crm) for role permissions and the promotion rules.
