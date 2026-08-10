import os
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


class WithdrawTransferApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test-withdraw-transfer.sqlite3"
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

    def _seed_account(self, initial_balance_minor: int) -> int:
        with self._connect() as connection:
            user_id = connection.execute(
                "INSERT INTO users(username, password_hash) VALUES (?, ?);",
                ("money-user", "hash"),
            ).lastrowid
            connection.execute(
                "INSERT INTO accounts(user_id, balance_minor) VALUES (?, ?);",
                (user_id, initial_balance_minor),
            )
            connection.commit()

        return user_id

    def _get_balance_minor(self, user_id: int) -> int:
        with self._connect() as connection:
            return connection.execute(
                "SELECT balance_minor FROM accounts WHERE user_id = ?;",
                (user_id,),
            ).fetchone()["balance_minor"]

    def _get_transactions(self, user_id: int) -> list[sqlite3.Row]:
        with self._connect() as connection:
            return connection.execute(
                """
                SELECT t.action_type, t.amount_minor, t.recipient_reference
                FROM transactions AS t
                INNER JOIN accounts AS a ON a.id = t.account_id
                WHERE a.user_id = ?
                ORDER BY t.id ASC;
                """,
                (user_id,),
            ).fetchall()

    def test_successful_withdraw_updates_balance_and_creates_history(self) -> None:
        user_id = self._seed_account(initial_balance_minor=10000)

        response = self.client.post(
            "/withdraw",
            json={"amount": "25.25"},
            headers={"X-User-Id": str(user_id)},
        )

        self.assertEqual(200, response.status_code)
        self.assertEqual({"balance": 74.75}, response.json())
        self.assertEqual(7475, self._get_balance_minor(user_id))

        transactions = self._get_transactions(user_id)
        self.assertEqual(1, len(transactions))
        self.assertEqual("withdraw", transactions[0]["action_type"])
        self.assertEqual(2525, transactions[0]["amount_minor"])

    def test_withdraw_insufficient_funds_does_not_mutate_balance_or_ledger(self) -> None:
        user_id = self._seed_account(initial_balance_minor=500)

        response = self.client.post(
            "/withdraw",
            json={"amount": "10.00"},
            headers={"X-User-Id": str(user_id)},
        )

        self.assertEqual(422, response.status_code)
        self.assertEqual("Insufficient funds.", response.json()["detail"])
        self.assertEqual(500, self._get_balance_minor(user_id))
        self.assertEqual([], self._get_transactions(user_id))

    def test_transfer_requires_recipient_reference_without_mutation(self) -> None:
        user_id = self._seed_account(initial_balance_minor=10000)

        response = self.client.post(
            "/transfer",
            json={"amount": "10.00", "recipient_reference": "   "},
            headers={"X-User-Id": str(user_id)},
        )

        self.assertEqual(422, response.status_code)
        self.assertEqual("Recipient reference is required.", response.json()["detail"])
        self.assertEqual(10000, self._get_balance_minor(user_id))
        self.assertEqual([], self._get_transactions(user_id))

    def test_transfer_insufficient_funds_does_not_mutate_balance_or_ledger(self) -> None:
        user_id = self._seed_account(initial_balance_minor=900)

        response = self.client.post(
            "/transfer",
            json={"amount": "10.00", "recipient_reference": "student-2"},
            headers={"X-User-Id": str(user_id)},
        )

        self.assertEqual(422, response.status_code)
        self.assertEqual("Insufficient funds.", response.json()["detail"])
        self.assertEqual(900, self._get_balance_minor(user_id))
        self.assertEqual([], self._get_transactions(user_id))

    def test_successful_transfer_updates_balance_and_records_recipient_reference(self) -> None:
        user_id = self._seed_account(initial_balance_minor=10000)

        response = self.client.post(
            "/transfer",
            json={"amount": "25.25", "recipient_reference": "student-2"},
            headers={"X-User-Id": str(user_id)},
        )

        self.assertEqual(200, response.status_code)
        self.assertEqual({"balance": 74.75}, response.json())
        self.assertEqual(7475, self._get_balance_minor(user_id))

        transactions = self._get_transactions(user_id)
        self.assertEqual(1, len(transactions))
        self.assertEqual("transfer", transactions[0]["action_type"])
        self.assertEqual(2525, transactions[0]["amount_minor"])
        self.assertEqual("student-2", transactions[0]["recipient_reference"])


if __name__ == "__main__":
    unittest.main()
