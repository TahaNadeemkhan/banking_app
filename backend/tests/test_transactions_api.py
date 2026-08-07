import os
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


class TransactionsApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test-transactions.sqlite3"
        self.previous_database_path = os.environ.get("DATABASE_PATH")
        os.environ["DATABASE_PATH"] = str(self.database_path)

        self.client_context = TestClient(app)
        self.client = self.client_context.__enter__()

    def tearDown(self) -> None:
        self.client_context.__exit__(None, None, None)

        if self.previous_database_path is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = self.previous_database_path

        self.temp_dir.cleanup()

    @contextmanager
    def _connect(self):
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON;")
        try:
            yield connection
        finally:
            connection.close()

    def _seed_account(self) -> int:
        with self._connect() as connection:
            user_id = connection.execute(
                "INSERT INTO users(username, password_hash) VALUES (?, ?);",
                ("history-user", "hash"),
            ).lastrowid
            connection.execute(
                "INSERT INTO accounts(user_id, balance_minor) VALUES (?, ?);",
                (user_id, 0),
            )
            connection.commit()

        return user_id

    def _get_account_id(self, user_id: int) -> int:
        with self._connect() as connection:
            return connection.execute(
                "SELECT id FROM accounts WHERE user_id = ?;",
                (user_id,),
            ).fetchone()["id"]

    def test_returns_required_transaction_fields(self) -> None:
        user_id = self._seed_account()
        account_id = self._get_account_id(user_id)

        with self._connect() as connection:
            connection.execute(
                "INSERT INTO transactions(account_id, action_type, amount_minor) VALUES (?, ?, ?);",
                (account_id, "deposit", 1234),
            )
            connection.execute(
                "INSERT INTO transactions(account_id, action_type, amount_minor) VALUES (?, ?, ?);",
                (account_id, "withdraw", 250),
            )
            connection.commit()

        response = self.client.get(
            "/transactions",
            headers={"X-User-Id": str(user_id)},
        )

        self.assertEqual(200, response.status_code)
        payload = response.json()
        self.assertIn("transactions", payload)
        self.assertEqual(2, len(payload["transactions"]))

        for item in payload["transactions"]:
            self.assertEqual({"action_type", "amount", "timestamp"}, set(item.keys()))
            self.assertIsInstance(item["action_type"], str)
            self.assertIsInstance(item["amount"], float)
            self.assertIsInstance(item["timestamp"], str)
            self.assertNotEqual("", item["timestamp"].strip())

    def test_returns_empty_collection_when_user_has_no_history(self) -> None:
        user_id = self._seed_account()

        response = self.client.get(
            "/transactions",
            headers={"X-User-Id": str(user_id)},
        )

        self.assertEqual(200, response.status_code)
        self.assertEqual({"transactions": []}, response.json())

    def test_returns_stable_ordering_across_repeated_requests(self) -> None:
        user_id = self._seed_account()
        account_id = self._get_account_id(user_id)

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO transactions(account_id, action_type, amount_minor, created_at)
                VALUES (?, ?, ?, ?);
                """,
                (account_id, "deposit", 500, "2026-01-01 10:00:00"),
            )
            connection.execute(
                """
                INSERT INTO transactions(account_id, action_type, amount_minor, created_at)
                VALUES (?, ?, ?, ?);
                """,
                (account_id, "withdraw", 200, "2026-01-01 10:00:00"),
            )
            connection.execute(
                """
                INSERT INTO transactions(account_id, action_type, amount_minor, created_at)
                VALUES (?, ?, ?, ?);
                """,
                (account_id, "transfer", 100, "2026-01-01 11:00:00"),
            )
            connection.commit()

        first_response = self.client.get(
            "/transactions",
            headers={"X-User-Id": str(user_id)},
        )
        second_response = self.client.get(
            "/transactions",
            headers={"X-User-Id": str(user_id)},
        )

        self.assertEqual(200, first_response.status_code)
        self.assertEqual(200, second_response.status_code)
        self.assertEqual(first_response.json(), second_response.json())

        ordered_actions = [
            row["action_type"] for row in first_response.json()["transactions"]
        ]
        self.assertEqual(["transfer", "withdraw", "deposit"], ordered_actions)


if __name__ == "__main__":
    unittest.main()
