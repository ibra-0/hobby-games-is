"""The actual defense walkthrough on a fresh, disposable PostgreSQL schema."""
import os
import secrets
import unittest
from unittest.mock import patch
from uuid import uuid4

import psycopg
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo

from app.auth.store import connect_db
from app.crm.integration import app
from app.inventory.demo import initialize

TEST_DSN = os.getenv("CRM_TEST_DATABASE_URL")


@unittest.skipUnless(TEST_DSN, "Set CRM_TEST_DATABASE_URL to run the full PostgreSQL demo.")
class FinalFlowTest(unittest.TestCase):
    def setUp(self):
        schema = f"defense_{uuid4().hex}"
        identifier = sql.Identifier(schema)
        with psycopg.connect(TEST_DSN) as db:
            db.execute(sql.SQL("CREATE SCHEMA {}").format(identifier))

        def cleanup():
            with psycopg.connect(TEST_DSN) as db:
                db.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(identifier))

        self.addCleanup(cleanup)
        dsn = make_conninfo(TEST_DSN, options=f"-c search_path={schema}")
        self.enterContext(patch.dict(os.environ, DATABASE_URL=dsn))
        self.client = self.enterContext(TestClient(app))
        password = secrets.token_urlsafe(18)
        with connect_db() as db:
            initialize(db, password)
            for table in ("products", "suppliers", "inventory", "orders", "order_items"):
                count = db.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(table))).fetchone()
                self.assertEqual(count["count"], 20)
            self.assertEqual(db.execute("SELECT count(*) FROM auth_accounts WHERE role='customer'").fetchone()["count"], 20)
        self.headers = {}
        for role in ("customer", "employee", "manager"):
            session = self.call(None, "/auth/login", "POST", {"email": f"{role}@example.test", "password": password})
            self.headers[role] = {"Authorization": "Bearer " + session["access_token"]}

    def call(self, role, path, method="GET", body=None, code=200):
        r = self.client.request(method, "/api" + path, headers=self.headers.get(role), json=body)
        self.assertEqual(r.status_code, code, (path, r.text))
        return r.json()

    def test_pickup_and_replenishment(self):
        customer, staff, manager = "customer", "employee", "manager"
        for role, paths in ((manager, ["/inventory", "/orders", "/crm/me"]),
                            (customer, ["/erp/orders/queue", "/inventory", "/dashboard"]),
                            (staff, ["/orders", "/crm/me", "/dashboard"])):
            for path in paths:
                self.call(role, path, code=403)

        def dashboard():
            data = self.call(manager, "/dashboard")
            return tuple(data[k] for k in ("total_revenue", "total_paid_orders", "average_order_value", "low_stock_products"))

        def stock():
            return self.call(None, "/products/" + product)["stock_quantity"]

        product = next(g["id"] for g in self.call(None, "/products") if g["name"] == "Carcassonne")
        picks = self.call(customer, "/recommendations", "POST", {
            "players": 4, "max_minutes": 45, "budget": 15000, "favorite_id": product,
        })
        self.assertEqual(picks[0]["name"], "Azul")
        self.assertEqual(self.call(customer, "/crm/me")["paid_order_count"], 1)
        order_id = str(uuid4())
        line = {"product_id": product, "quantity": 1}
        path = "/orders/" + order_id
        self.call(customer, "/orders", "POST", {"id": order_id, "items": [line]}, 201)
        self.assertFalse(any(o["id"] == order_id for o in self.call(staff, "/erp/orders/queue")))
        self.call(staff, path + "/status", "PATCH", {"status": "processing"}, 409)
        self.assertEqual((stock(), dashboard()), (3, (282300, 20, 14115, 3)))

        for _ in range(2):
            paid = self.call(customer, path + "/pay", "POST")
            self.assertEqual((paid["total_amount"], paid["status"]), (6990, "paid"))
        self.assertEqual((stock(), dashboard()), (2, (289290, 21, 13775.71, 4)))
        order = next(o for o in self.call(staff, "/erp/orders/queue") if o["id"] == order_id)
        self.assertEqual(order["items"][0]["name"], "Carcassonne")
        self.call(customer, path + "/status", "PATCH", {"status": "processing"}, 403)
        self.call(staff, path + "/status", "PATCH", {"status": "ready"}, 409)
        for stage in ("processing", "ready", "completed"):
            self.call(staff, path + "/status", "PATCH", {"status": stage})
            self.assertEqual(self.call(customer, path)["status"], stage)
            self.assertEqual(self.call(customer, "/crm/me/orders")[0]["status"], stage)
        self.assertFalse(any(o["id"] == order_id for o in self.call(staff, "/erp/orders/queue")))
        profile = self.call(customer, "/crm/me")
        self.assertEqual((profile["customer_group"], profile["paid_order_count"]), ("regular", 2))
        self.assertEqual(profile["reward"], {"percent": 10, "status": "available"})

        reorder = "/inventory/reorder"
        row = next(g for g in self.call(staff, reorder) if g["product_id"] == product)
        self.assertEqual((row["stock_quantity"], row["reorder_quantity"], row["delivery_days"]), (2, 6, 2))
        purchase = {"product_id": product, "quantity": 6}
        shipment = self.call(staff, reorder, "POST", purchase, 201)
        self.call(staff, reorder, "POST", purchase, 409)
        self.assertEqual(stock(), 2)
        for _ in range(2):
            self.call(staff, reorder + "/" + shipment["id"] + "/receive", "POST")
        self.assertEqual((stock(), dashboard()[-1]), (8, 3))
        for discount in (699, 0):
            next_order = self.call(customer, "/orders", "POST", {"id": str(uuid4()), "items": [line]}, 201)
            sale = self.call(customer, "/orders/" + next_order["id"] + "/pay", "POST")
            self.assertEqual((sale["discount_amount"], sale["total_amount"]), (discount, 6990 - discount))
        self.assertEqual(dashboard()[:2], (302571, 23))
        self.assertEqual(self.call(customer, "/crm/me")["reward"]["status"], "redeemed")
