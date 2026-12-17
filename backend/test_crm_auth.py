import os
import secrets
import unittest
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import psycopg
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo

from app.auth.passwords import hash_password
from app.auth.store import connect_db
from app.crm.checkout import CheckoutConflict, cancel_unpaid_order, quote_order, settle_verified_payment
from app.crm.integration import app

TEST_DSN = os.getenv("CRM_TEST_DATABASE_URL")


@unittest.skipUnless(TEST_DSN, "Set CRM_TEST_DATABASE_URL to a PostgreSQL test database.")
class CrmAuthTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        schema = f"crm_test_{uuid4().hex}"
        identifier = sql.Identifier(schema)
        with psycopg.connect(TEST_DSN) as db:
            db.execute(sql.SQL("CREATE SCHEMA {}").format(identifier))

        def drop_test_schema():
            with psycopg.connect(TEST_DSN) as db:
                db.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(identifier))

        cls.addClassCleanup(drop_test_schema)
        dsn = make_conninfo(TEST_DSN, options=f"-c search_path={schema}")
        cls.enterClassContext(patch.dict(os.environ, DATABASE_URL=dsn))
        with connect_db() as db:
            for file in ("crm/local_erp.sql", "auth/schema.sql", "crm/schema.sql", "inventory/schema.sql"):
                db.execute((Path(__file__).parent / "app" / file).read_text())
        cls.password = secrets.token_urlsafe(18)
        cls.password_hash = hash_password(cls.password)

    def setUp(self):
        self.client = self.enterContext(TestClient(app))
        self.users = {}
        with connect_db() as db:
            db.execute("TRUNCATE auth_accounts, orders, products, inventory CASCADE")
            for name, role in (("customer", "customer"), ("other", "customer"),
                               ("employee", "employee"), ("manager", "manager")):
                self.users[name] = uuid4()
                db.execute(
                    "INSERT INTO auth_accounts (id, email, display_name, role, password_hash) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (self.users[name], f"{name}@example.test", name.title(), role, self.password_hash),
                )

    def login(self, name):
        response = self.client.post("/api/auth/login", json={
            "email": f" {name.upper()}@example.test ", "password": self.password,
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        payload = response.json()
        self.assertEqual(set(payload["account"]), {"id", "email", "display_name", "role"})
        return {"Authorization": f"Bearer {payload['access_token']}"}

    def order(self, name="customer", payment="pending", status="pending"):
        order_id = uuid4()
        with connect_db() as db:
            db.execute(
                "INSERT INTO orders (id, customer_id, total_amount, payment_status, status) "
                "VALUES (%s, %s, 1000, %s, %s)",
                (order_id, self.users[name], payment, status),
            )
        return order_id

    def quote(self, order_id):
        with connect_db() as db:
            return quote_order(db, order_id)

    def settle(self, order_id, amount=Decimal("1000"), payment_id=None):
        with connect_db() as db:
            return settle_verified_payment(db, order_id, payment_id or f"test:{order_id}", amount)

    def profile(self, headers):
        return self.client.get("/api/crm/me", headers=headers).json()

    def test_role_matrix_and_unauthorized_access(self):
        order_id = self.order(payment="paid")
        self.order(payment="paid", status="completed")
        self.order()
        paths = {"customer": "/api/crm/me", "employee": "/api/erp/orders/queue", "manager": "/api/dashboard"}
        for path in (*paths.values(), "/api/crm/me/orders", "/api/auth/me"):
            self.assertEqual(self.client.get(path).status_code, 401)
            self.assertEqual(self.client.get(path, headers={"Authorization": "Bearer invalid"}).status_code, 401)
        for role in paths:
            with self.subTest(role=role):
                headers = self.login(role)
                self.assertEqual(self.client.get("/api/auth/me", headers=headers).json()["role"], role)
                for owner, path in paths.items():
                    response = self.client.get(path, headers=headers)
                    self.assertEqual(response.status_code, 200 if role == owner else 403)
                    if role == owner == "employee":
                        self.assertEqual([order["id"] for order in response.json()], [str(order_id)])
                self.assertEqual(
                    self.client.get("/api/crm/me/orders", headers=headers).status_code,
                    200 if role == "customer" else 403,
                )

    def test_history_is_scoped_to_authenticated_customer(self):
        own = self.order(payment="paid")
        other = self.order("other", payment="paid")
        self.order()
        self.order(payment="paid", status="cancelled")
        for name, expected, requested in (("customer", own, "other"), ("other", other, "customer")):
            headers = self.login(name)
            response = self.client.get(
                "/api/crm/me/orders", headers=headers, params={"customer_id": self.users[requested]},
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual([order["id"] for order in response.json()], [str(expected)])
            self.assertEqual(self.profile(headers)["paid_order_count"], 1)

    def test_erp_simultaneous_payment_and_retry(self):
        product_id = uuid4()
        with connect_db() as db:
            db.execute(
                "INSERT INTO products VALUES (%s, 'Final box', 'Strategy', 1234.56, 2, 4, 40, 'easy', '{}'::text[])",
                (product_id,),
            )
            db.execute(
                "INSERT INTO inventory (product_id, stock_quantity, min_stock, target_stock) VALUES (%s, 1, 1, 5)",
                (product_id,),
            )

        buyer = self.login("customer")
        other = self.login("other")
        # Both customers qualify before checkout. The unsuccessful payment must
        # leave their loyalty reward available for a later stocked order.
        for name in ("customer", "other"):
            for _ in range(2):
                self.order(name, payment="paid", status="completed")

        def create(headers):
            checkout = {"id": str(uuid4()), "items": [{"product_id": str(product_id), "quantity": 1}]}
            response = self.client.post("/api/orders", headers=headers, json=checkout)
            self.assertEqual(response.status_code, 201, response.text)
            self.assertEqual(response.json()["total_amount"], 1234.56)
            retried = self.client.post("/api/orders", headers=headers, json=checkout)
            self.assertEqual(retried.json(), response.json())
            return f"/api/orders/{checkout['id']}"

        buyer_order = create(buyer)
        other_order = create(other)
        self.assertEqual(self.client.get(buyer_order, headers=other).status_code, 404)
        self.assertEqual(self.client.post(f"{buyer_order}/pay", headers=other).status_code, 404)

        def pay(path, headers):
            return self.client.post(f"{path}/pay", headers=headers)

        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = [pool.submit(pay, buyer_order, buyer), pool.submit(pay, other_order, other)]
            first, second = [response.result(timeout=10) for response in responses]
        self.assertCountEqual([first.status_code, second.status_code], [200, 409])

        for response, path, headers in ((first, buyer_order, buyer), (second, other_order, other)):
            if response.status_code == 200:
                paid_order = response.json()
                self.assertEqual(paid_order["discount_amount"], 123.46)
                self.assertEqual(paid_order["total_amount"], 1111.10)
                self.assertEqual(pay(path, headers).json(), paid_order)
            else:
                self.assertEqual(self.profile(headers)["reward"]["status"], "available")
                pending = self.client.get(path, headers=headers).json()
                self.assertEqual(pending["payment_status"], "pending")
                self.assertEqual(pending["discount_amount"], 0)
                cancelled = self.client.post(f"{path}/cancel", headers=headers).json()
                self.assertEqual(cancelled["status"], "cancelled")

        game = self.client.get(f"/api/products/{product_id}").json()
        self.assertEqual((game["stock_quantity"], game["price"]), (0, 1234.56))

    def test_invalid_login_logout_expiry_and_account_deactivation(self):
        response = self.client.post("/api/auth/login", json={"email": "customer@example.test", "password": "wrong"})
        self.assertEqual(response.status_code, 401)
        malformed = self.client.post("/api/auth/login", json={"email": [], "password": self.password})
        self.assertEqual(malformed.status_code, 422)
        self.assertNotIn(self.password, malformed.text)

        headers = self.login("customer")
        self.assertEqual(self.client.post("/api/auth/logout", headers=headers).status_code, 204)
        self.assertEqual(self.client.get("/api/auth/me", headers=headers).status_code, 401)
        headers = self.login("customer")
        with connect_db() as db:
            db.execute("UPDATE auth_sessions SET expires_at = now() - interval '1 minute'")
        self.assertEqual(self.client.get("/api/auth/me", headers=headers).status_code, 401)
        headers = self.login("customer")
        with connect_db() as db:
            db.execute("UPDATE auth_accounts SET is_active = false WHERE id = %s", (self.users["customer"],))
        self.assertEqual(self.client.get("/api/auth/me", headers=headers).status_code, 401)

    def test_discount_applies_to_every_order_after_two_successful_payments(self):
        headers = self.login("customer")
        for count in (1, 2):
            order_id = self.order()
            self.assertEqual(self.quote(order_id).total_amount, 1000)
            self.assertTrue(self.settle(order_id))
            self.assertFalse(self.settle(order_id))
            profile = self.profile(headers)
            self.assertEqual(profile["paid_order_count"], count)
        self.assertEqual(profile["customer_group"], "regular")
        self.assertEqual(profile["reward"], {"percent": 10, "status": "available"})

        third = self.order()
        quote = self.quote(third)
        self.assertEqual(quote.discount_amount, 100)
        self.assertEqual(self.quote(third), quote)
        self.assertEqual(self.profile(headers)["reward"]["status"], "available")
        with self.assertRaises(CheckoutConflict):
            self.settle(third)
        self.assertTrue(self.settle(third, quote.total_amount))
        self.assertFalse(self.settle(third, quote.total_amount))
        profile = self.profile(headers)
        self.assertEqual(profile["reward"]["status"], "available")
        self.assertEqual(profile["paid_order_count"], 3)
        # An existing account that used the old one-time offer still qualifies.
        with connect_db() as db:
            db.execute(
                "UPDATE crm_loyalty SET redeemed = true, reward_order_id = %s WHERE customer_id = %s",
                (third, self.users["customer"]),
            )
        self.assertEqual(self.profile(headers)["reward"]["status"], "available")
        fourth = self.order()
        self.assertEqual(self.quote(fourth).discount_amount, 100)
        self.assertTrue(self.settle(fourth, Decimal("900")))
        history = self.client.get("/api/crm/me/orders", headers=headers).json()
        discounted = next(order for order in history if order["id"] == str(third))
        self.assertEqual((discounted["total_amount"], discounted["discount_amount"]), (900, 100))
        manager = self.client.get("/api/dashboard", headers=self.login("manager")).json()
        self.assertEqual(manager["total_revenue"], 3800)

    def test_concurrent_quotes_and_payment_retries(self):
        for _ in range(2):
            self.order(payment="paid", status="completed")
        orders = [self.order(), self.order()]
        with ThreadPoolExecutor(max_workers=2) as pool:
            quotes = list(pool.map(self.quote, orders))
            self.assertEqual([quote.total_amount for quote in quotes], [900, 900])
            discounted_order = orders[0]
            results = list(pool.map(lambda _: self.settle(discounted_order, Decimal("900")), range(2)))
        self.assertCountEqual(results, [True, False])
        with self.assertRaises(CheckoutConflict):
            self.settle(orders[1], Decimal("900"), payment_id=f"test:{discounted_order}")

    def test_cancellation_keeps_regular_discount_available(self):
        for _ in range(2):
            self.order(payment="paid")
        headers = self.login("customer")
        abandoned = self.order()
        self.assertEqual(self.quote(abandoned).total_amount, 900)
        with connect_db() as db:
            cancel_unpaid_order(db, abandoned)
        with self.assertRaises(CheckoutConflict):
            self.settle(abandoned, Decimal("900"))
        self.assertEqual(self.profile(headers)["reward"]["status"], "available")
        self.assertEqual(self.quote(self.order()).total_amount, 900)

    def test_payment_rolls_back_with_erp_failure_and_stays_idempotent_after_refund(self):
        self.order(payment="paid")
        order_id = self.order()
        self.quote(order_id)
        with self.assertRaisesRegex(RuntimeError, "Simulated ERP failure"):
            with connect_db() as db:
                self.assertTrue(settle_verified_payment(db, order_id, f"test:{order_id}", Decimal("1000")))
                raise RuntimeError("Simulated ERP failure")

        headers = self.login("customer")
        self.assertEqual(self.profile(headers)["paid_order_count"], 1)
        self.assertTrue(self.settle(order_id))
        self.assertEqual(self.profile(headers)["reward"]["status"], "available")
        with connect_db() as db:
            db.execute("UPDATE orders SET payment_status = 'refunded' WHERE id = %s", (order_id,))
        self.assertFalse(self.settle(order_id))
        profile = self.profile(headers)
        self.assertEqual(profile["paid_order_count"], 1)
        self.assertEqual(profile["customer_group"], "regular")


if __name__ == "__main__":
    unittest.main()
