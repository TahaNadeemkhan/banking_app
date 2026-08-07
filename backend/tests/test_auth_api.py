import os
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


class AuthApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test-auth.sqlite3"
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

    def test_register_creates_user_and_account_and_returns_token(self) -> None:
        response = self.client.post(
            "/register",
            json={"username": "new-user", "password": "secret-pass"},
        )

        self.assertEqual(201, response.status_code)
        payload = response.json()
        self.assertIn("token", payload)
        self.assertIsInstance(payload["token"], str)
        self.assertNotEqual("", payload["token"].strip())

        with self._connect() as connection:
            user = connection.execute(
                "SELECT id, username, password_hash FROM users WHERE username = ?;",
                ("new-user",),
            ).fetchone()
            self.assertIsNotNone(user)
            self.assertEqual("new-user", user["username"])
            self.assertNotEqual("secret-pass", user["password_hash"])

            account = connection.execute(
                "SELECT balance_minor FROM accounts WHERE user_id = ?;",
                (user["id"],),
            ).fetchone()
            self.assertIsNotNone(account)
            self.assertEqual(0, account["balance_minor"])

    def test_login_accepts_valid_credentials_and_rejects_invalid_credentials(self) -> None:
        register_response = self.client.post(
            "/register",
            json={"username": "login-user", "password": "correct-password"},
        )
        self.assertEqual(201, register_response.status_code)

        login_response = self.client.post(
            "/login",
            json={"username": "login-user", "password": "correct-password"},
        )
        self.assertEqual(200, login_response.status_code)
        self.assertIn("token", login_response.json())

        invalid_response = self.client.post(
            "/login",
            json={"username": "login-user", "password": "wrong-password"},
        )
        self.assertEqual(401, invalid_response.status_code)
        self.assertEqual("Invalid username or password.", invalid_response.json()["detail"])

    def test_auth_token_from_login_accesses_protected_endpoints(self) -> None:
        register_response = self.client.post(
            "/register",
            json={"username": "token-user", "password": "banking-pass"},
        )
        self.assertEqual(201, register_response.status_code)

        login_response = self.client.post(
            "/login",
            json={"username": "token-user", "password": "banking-pass"},
        )
        self.assertEqual(200, login_response.status_code)
        token = login_response.json()["token"]
        auth_headers = {"Authorization": f"Bearer {token}"}

        deposit_response = self.client.post(
            "/deposit",
            json={"amount": "10.00"},
            headers=auth_headers,
        )
        self.assertEqual(200, deposit_response.status_code)
        self.assertEqual({"balance": 10.0}, deposit_response.json())

        transactions_response = self.client.get("/transactions", headers=auth_headers)
        self.assertEqual(200, transactions_response.status_code)
        self.assertEqual(1, len(transactions_response.json()["transactions"]))


if __name__ == "__main__":
    unittest.main()
