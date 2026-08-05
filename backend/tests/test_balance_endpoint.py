import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db.migrate import apply_migrations
from app.main import app


class BalanceEndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.database_path = Path(tempfile.mkdtemp()) / "test-banking.sqlite3"
        cls.previous_database_path = os.environ.get("DATABASE_PATH")
        os.environ["DATABASE_PATH"] = str(cls.database_path)

        apply_migrations()

    @classmethod
    def tearDownClass(cls) -> None:
        if cls.previous_database_path is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = cls.previous_database_path

    def setUp(self) -> None:
        with sqlite3.connect(self.database_path) as connection:
            connection.execute("PRAGMA foreign_keys = ON;")
            connection.execute("DELETE FROM accounts;")
            connection.execute("DELETE FROM users;")
            self.user_id = connection.execute(
                "INSERT INTO users(username, password_hash) VALUES (?, ?);",
                ("balance-user", "hash"),
            ).lastrowid
            connection.execute(
                "INSERT INTO accounts(user_id, balance_minor) VALUES (?, ?);",
                (self.user_id, 12345),
            )
            connection.commit()

    def test_returns_latest_persisted_balance_for_authenticated_user(self) -> None:
        with sqlite3.connect(self.database_path) as connection:
            connection.execute(
                "UPDATE accounts SET balance_minor = ? WHERE user_id = ?;",
                (87654, self.user_id),
            )
            connection.commit()

        with TestClient(app) as client:
            response = client.get(
                "/balance", headers={"Authorization": f"Bearer {self.user_id}"}
            )

        self.assertEqual(200, response.status_code)
        self.assertEqual(876.54, response.json()["balance"])

    def test_returns_normalized_numeric_balance_amount(self) -> None:
        with TestClient(app) as client:
            response = client.get(
                "/balance", headers={"Authorization": f"Bearer {self.user_id}"}
            )

        self.assertEqual(200, response.status_code)
        payload = response.json()
        self.assertIn("balance", payload)
        self.assertIsInstance(payload["balance"], float)
        self.assertEqual(123.45, payload["balance"])

    def test_returns_401_for_signed_out_request(self) -> None:
        with TestClient(app) as client:
            response = client.get("/balance")

        self.assertEqual(401, response.status_code)


if __name__ == "__main__":
    unittest.main()
