# Hobby Games Kazakhstan · BI and game recommendations

Razyyev Ibrakhim · BIS final project · feature/bi-ai

Run the local demo with Python 3.11 and Node 22.12+ in two terminals from the repository root.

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

Open the local URL printed by Vite. The demo uses 20 sample games, 20 stock rows and 42 fictional paid orders in memory. Restarting the API restores the fixture. The local preview exposes both roles for rehearsal. Keep it on localhost.

## What to demonstrate

1. Enter four players, 45 minutes, ₸15,000 and Carcassonne as the favorite. Azul ranks first because of its shared tile mechanic, strategy category and difficulty. Reduce the budget to ₸1 to check the empty state.
2. Open the manager dashboard. Use the daily bars to choose when to promote games and the low-stock table to plan purchases. The four cards use the entire order history and current stock.
3. After connecting checkout, buy one Carcassonne from an initial stock of three with a threshold of two. Refresh the dashboard. Paid orders increase by one, revenue increases by the final charge, the average updates and Carcassonne appears in low stock.

Run `python -m unittest -v test_bi` from backend with the environment activated. This simulates the sale and checks the API. Run `npm run build` from frontend to check TypeScript and create the production bundle.

See [API and integration](API_CONTRACT.md) for the shared application setup.
