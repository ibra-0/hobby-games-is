# Hobby Games Kazakhstan

A board game pickup pilot for Almaty. React and FastAPI share one PostgreSQL database. All names, transactions and supplier details are fictional. Payments run in test mode.

## Launch a fresh demo

Use macOS or Linux with Python 3.12, Node 22.12+ and PostgreSQL 16 binaries (`initdb`, `pg_ctl`) on PATH. Run from the repository root as a normal user. Install dependencies once.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-bi.txt
npm ci --prefix frontend
sh demo.sh
```

Choose a password of 12–256 characters for the three demo accounts. Open [127.0.0.1:5173](http://127.0.0.1:5173) in three tabs. Use the application's refresh buttons. A browser reload signs you out of that tab.

| Account | What to check |
| --- | --- |
| `customer@example.test` | Game finder, shop, cart, orders and loyalty |
| `employee@example.test` | Pickup queue, inventory and suppliers |
| `manager@example.test` | Revenue, order count, average purchase and low stock |

Each `sh demo.sh` builds the frontend and starts a new private PostgreSQL instance with 20 customers, games, suppliers, stock rows, orders and order lines each. Ctrl+C stops the demo and discards only its temporary data. To rehearse on a phone, use `sh demo.sh --host 0.0.0.0` on a trusted private network and visit the computer's LAN IP at port 5173. Use a disposable password for this HTTP demo.

## Test one pickup

1. On the customer tab, choose Carcassonne as a favorite in **Game finder**. Four players, 45 minutes and ₸15,000 put Azul first. In **Shop**, buy one Carcassonne using **Cart → Pay (test)**. Copy the short reference.
2. Refresh employee **Orders**, find the reference and select **Start packing → Mark ready**. Inventory shows two boxes and suggests six more from Steppe Games.
3. Refresh customer **Orders**. Check **Ready for pickup** and the 10% discount on all future orders in **My account** after the second paid order.
4. Refresh the manager dashboard. Revenue moves from ₸282,300 to ₸289,290. Paid orders rise from 20 to 21 and low-stock products from 3 to 4. Then mark the order picked up, record the reorder and receive six boxes. Stock reaches eight.

[10-minute defense](docs/DEFENSE.md) · [Team contributions](output/pdf/Team-contributions.pdf) · [API contract](API_CONTRACT.md)

## Tests and persistent data

Run `npm run build --prefix frontend`. For the full Python suite use a running test PostgreSQL server and a database in which you can create schemas. Each integration suite removes only its own temporary schema.

```sh
cd backend
CRM_TEST_DATABASE_URL=postgresql:///postgres ../.venv/bin/python -m unittest discover -v
```

For persistent use, set `DATABASE_URL` to an empty PostgreSQL database and run `python -m app.inventory.demo init` once from `backend` with the virtual environment active. Run `python -m uvicorn app.crm.integration:app --port 8127` there and `HOBBY_API_TARGET=http://127.0.0.1:8127 npm run dev` from `frontend` in a second terminal. The standalone SQLite fixture in `backend/demo.py` is only for BI unit tests.
