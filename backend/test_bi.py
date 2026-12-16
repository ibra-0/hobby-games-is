import unittest
from fastapi.testclient import TestClient
from demo import app, fixture


class ModuleTest(unittest.TestCase):
    def test_recommendations(self):
        client = TestClient(app)
        products = client.get("/api/products").json()
        favorite = next(g for g in products if g["name"] == "Carcassonne")
        criteria = dict(players=4, max_minutes=45, budget=15000, favorite_id=favorite["id"])
        picks = client.post("/api/recommendations", json=criteria).json()
        self.assertEqual(picks[0]["name"], "Azul")
        self.assertTrue(all(g["stock_quantity"] > 0 and g["price"] <= 15000 for g in picks))
        self.assertEqual(client.post("/api/recommendations", json={**criteria, "budget": 1}).json(), [])

    def test_sale(self):
        client = TestClient(app)
        before = client.get("/api/dashboard").json()
        with fixture:
            fixture.execute("INSERT INTO orders VALUES (date('now'),6990,'paid','paid')")
            fixture.execute("INSERT INTO orders VALUES (date('now'),9999,'pending','pending')")
            fixture.execute("UPDATE inventory SET stock_quantity=2 WHERE product_id=(SELECT id FROM products WHERE name='Carcassonne')")
        after = client.get("/api/dashboard").json()
        self.assertEqual(after["total_revenue"], before["total_revenue"] + 6990)
        self.assertEqual(after["total_paid_orders"], before["total_paid_orders"] + 1)
        self.assertEqual(after["low_stock_products"], before["low_stock_products"] + 1)
        self.assertAlmostEqual(after["average_order_value"], after["total_revenue"]/after["total_paid_orders"], places=2)
