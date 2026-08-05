import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.auth import AUTH_ERROR_DETAIL, create_session_token
from app.main import app


PROTECTED_ENDPOINTS = [
    ("GET", "/balance"),
    ("POST", "/deposit"),
    ("POST", "/withdraw"),
    ("POST", "/transfer"),
    ("GET", "/transactions"),
]


class AuthProtectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.database_path = Path(self.temp_dir.name) / "test-auth.sqlite3"

        self.previous_database_path = os.environ.get("DATABASE_PATH")
        os.environ["DATABASE_PATH"] = str(self.database_path)

        self.previous_session_secret = os.environ.get("SESSION_SECRET")
        os.environ["SESSION_SECRET"] = "test-session-secret"

    def tearDown(self) -> None:
        if self.previous_database_path is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = self.previous_database_path

        if self.previous_session_secret is None:
            os.environ.pop("SESSION_SECRET", None)
        else:
            os.environ["SESSION_SECRET"] = self.previous_session_secret

        self.temp_dir.cleanup()

    def _request(self, client: TestClient, method: str, path: str, **kwargs):
        if method == "GET":
            return client.get(path, **kwargs)

        return client.post(path, json={}, **kwargs)

    def _assert_unauthorized(self, response) -> None:
        self.assertEqual(401, response.status_code)
        self.assertEqual({"detail": AUTH_ERROR_DETAIL}, response.json())

    def test_missing_authorization_returns_401_for_all_protected_routes(self) -> None:
        with TestClient(app) as client:
            for method, path in PROTECTED_ENDPOINTS:
                response = self._request(client, method, path)
                self._assert_unauthorized(response)

    def test_invalid_or_expired_token_returns_401(self) -> None:
        valid_token = create_session_token(user_id=42, expires_in_seconds=60)
        tampered_token = f"{valid_token}tampered"
        expired_token = create_session_token(user_id=42, expires_in_seconds=-1)

        with TestClient(app) as client:
            for token in ["bad-format", tampered_token, expired_token]:
                response = self._request(
                    client,
                    "POST",
                    "/deposit",
                    headers={"Authorization": f"Bearer {token}"},
                )
                self._assert_unauthorized(response)

    def test_valid_token_reaches_handlers_with_resolved_user_identity(self) -> None:
        token = create_session_token(user_id=77, expires_in_seconds=120)
        headers = {"Authorization": f"Bearer {token}"}

        with TestClient(app) as client:
            for method, path in PROTECTED_ENDPOINTS:
                response = self._request(client, method, path, headers=headers)
                self.assertEqual(200, response.status_code)
                self.assertEqual(77, response.json()["user_id"])

    def test_rejected_token_does_not_mutate_account_data(self) -> None:
        with TestClient(app) as client:
            with sqlite3.connect(self.database_path) as connection:
                before_accounts = connection.execute("SELECT COUNT(*) FROM accounts;").fetchone()[0]
                before_transactions = connection.execute(
                    "SELECT COUNT(*) FROM transactions;"
                ).fetchone()[0]

            response = self._request(
                client,
                "POST",
                "/deposit",
                headers={"Authorization": "Bearer invalid.token"},
            )
            self._assert_unauthorized(response)

            with sqlite3.connect(self.database_path) as connection:
                after_accounts = connection.execute("SELECT COUNT(*) FROM accounts;").fetchone()[0]
                after_transactions = connection.execute(
                    "SELECT COUNT(*) FROM transactions;"
                ).fetchone()[0]

            self.assertEqual(before_accounts, after_accounts)
            self.assertEqual(before_transactions, after_transactions)


if __name__ == "__main__":
    unittest.main()
