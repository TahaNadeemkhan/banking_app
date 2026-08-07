import os
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


class TransferApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test-transfer.sqlite3"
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
                ("learner", "hash"),
            ).lastrowid
            connection.execute(
                "INSERT INTO accounts(user_id, balance_minor) VALUES (?, ?);",
                (user_id, initial_balance_minor),
            )
            connection.commit()

        return user_id

    def _get_account_balance_minor(self, user_id: int) -> int:
        with self._connect() as connection:
            return connection.execute(
                "SELECT balance_minor FROM accounts WHERE user_id = ?;",
                (user_id,),
            ).fetchone()["balance_minor"]

    def _get_transfer_transactions(self, user_id: int) -> list[sqlite3.Row]:
        with self._connect() as connection:
            return connection.execute(
                """
                SELECT t.action_type, t.amount_minor, t.recipient_reference
                FROM transactions AS t
                INNER JOIN accounts AS a ON a.id = t.account_id
                WHERE a.user_id = ? AND t.action_type = 'transfer'
                ORDER BY t.id ASC;
                """,
                (user_id,),
            ).fetchall()

    def test_missing_recipient_reference_returns_validation_error_without_mutations(self) -> None:
        user_id = self._seed_account(initial_balance_minor=20000)

        invalid_cases = [
            {},
            {"recipient_reference": None},
            {"recipient_reference": ""},
            {"recipient_reference": "   "},
        ]

        for partial_payload in invalid_cases:
            with self.subTest(payload=partial_payload):
                payload = {"amount": "10.00", **partial_payload}
                response = self.client.post(
                    "/transfer",
                    json=payload,
                    headers={"X-User-Id": str(user_id)},
                )

                self.assertEqual(422, response.status_code)
                self.assertEqual("Recipient reference is required.", response.json()["detail"])

        self.assertEqual(20000, self._get_account_balance_minor(user_id))
        self.assertEqual([], self._get_transfer_transactions(user_id))

    def test_transfer_rejects_insufficient_funds_without_mutations(self) -> None:
        user_id = self._seed_account(initial_balance_minor=1250)

        response = self.client.post(
            "/transfer",
            json={"amount": "20.00", "recipient_reference": "friend-001"},
            headers={"X-User-Id": str(user_id)},
        )

        self.assertEqual(400, response.status_code)
        self.assertEqual("Insufficient funds.", response.json()["detail"])
        self.assertEqual(1250, self._get_account_balance_minor(user_id))
        self.assertEqual([], self._get_transfer_transactions(user_id))

    def test_successful_transfer_debits_balance_and_writes_single_history_row(self) -> None:
        user_id = self._seed_account(initial_balance_minor=10000)

        response = self.client.post(
            "/transfer",
            json={"amount": "35.75", "recipient_reference": "recipient-A"},
            headers={"X-User-Id": str(user_id)},
        )

        self.assertEqual(200, response.status_code)
        self.assertEqual({"balance": 64.25}, response.json())
        self.assertEqual(6425, self._get_account_balance_minor(user_id))

        transactions = self._get_transfer_transactions(user_id)
        self.assertEqual(1, len(transactions))
        self.assertEqual("transfer", transactions[0]["action_type"])
        self.assertEqual(3575, transactions[0]["amount_minor"])
        self.assertEqual("recipient-A", transactions[0]["recipient_reference"])


if __name__ == "__main__":
    unittest.main()
