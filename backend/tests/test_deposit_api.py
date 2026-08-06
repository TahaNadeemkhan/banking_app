import os
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


class DepositApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test-deposit.sqlite3"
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

    def _get_deposit_transactions(self, user_id: int) -> list[sqlite3.Row]:
        with self._connect() as connection:
            return connection.execute(
                """
                SELECT t.action_type, t.amount_minor
                FROM transactions AS t
                INNER JOIN accounts AS a ON a.id = t.account_id
                WHERE a.user_id = ?
                ORDER BY t.id ASC;
                """,
                (user_id,),
            ).fetchall()

    def test_rejects_invalid_amounts_without_mutations(self) -> None:
        user_id = self._seed_account(initial_balance_minor=15000)

        invalid_cases = [
            ("", "Amount is required."),
            ("   ", "Amount is required."),
            ("abc", "Amount must be a numeric value."),
            (0, "Amount must be greater than zero."),
            (-20, "Amount must be greater than zero."),
        ]

        for invalid_amount, expected_detail in invalid_cases:
            with self.subTest(amount=invalid_amount):
                response = self.client.post(
                    "/deposit",
                    json={"amount": invalid_amount},
                    headers={"X-User-Id": str(user_id)},
                )

                self.assertEqual(422, response.status_code)
                self.assertEqual(expected_detail, response.json()["detail"])

        self.assertEqual(15000, self._get_account_balance_minor(user_id))
        self.assertEqual([], self._get_deposit_transactions(user_id))

    def test_successful_deposit_updates_balance_and_writes_single_history_row(self) -> None:
        user_id = self._seed_account(initial_balance_minor=10000)

        response = self.client.post(
            "/deposit",
            json={"amount": "25.25"},
            headers={"X-User-Id": str(user_id)},
        )

        self.assertEqual(200, response.status_code)
        self.assertEqual({"balance": 125.25}, response.json())
        self.assertEqual(12525, self._get_account_balance_minor(user_id))

        transactions = self._get_deposit_transactions(user_id)
        self.assertEqual(1, len(transactions))
        self.assertEqual("deposit", transactions[0]["action_type"])
        self.assertEqual(2525, transactions[0]["amount_minor"])

    def test_writes_one_history_row_per_success_and_none_for_failed_validation(self) -> None:
        user_id = self._seed_account(initial_balance_minor=5000)

        first_response = self.client.post(
            "/deposit",
            json={"amount": "10.00"},
            headers={"X-User-Id": str(user_id)},
        )
        self.assertEqual(200, first_response.status_code)

        failed_response = self.client.post(
            "/deposit",
            json={"amount": "not-a-number"},
            headers={"X-User-Id": str(user_id)},
        )
        self.assertEqual(422, failed_response.status_code)

        second_response = self.client.post(
            "/deposit",
            json={"amount": "5.50"},
            headers={"X-User-Id": str(user_id)},
        )
        self.assertEqual(200, second_response.status_code)

        self.assertEqual(6550, self._get_account_balance_minor(user_id))
        transactions = self._get_deposit_transactions(user_id)
        self.assertEqual(2, len(transactions))
        self.assertEqual([1000, 550], [row["amount_minor"] for row in transactions])


if __name__ == "__main__":
    unittest.main()
