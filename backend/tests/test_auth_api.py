import os
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.auth import resolve_authenticated_user
from app.main import app


class AuthApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "auth-api.sqlite3"

        self.previous_database_path = os.environ.get("DATABASE_PATH")
        self.previous_token_secret = os.environ.get("AUTH_TOKEN_SECRET")
        self.previous_token_ttl = os.environ.get("AUTH_TOKEN_TTL_SECONDS")

        os.environ["DATABASE_PATH"] = str(self.database_path)
        os.environ["AUTH_TOKEN_SECRET"] = "test-auth-secret"
        os.environ["AUTH_TOKEN_TTL_SECONDS"] = "3600"

    def tearDown(self) -> None:
        if self.previous_database_path is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = self.previous_database_path

        if self.previous_token_secret is None:
            os.environ.pop("AUTH_TOKEN_SECRET", None)
        else:
            os.environ["AUTH_TOKEN_SECRET"] = self.previous_token_secret

        if self.previous_token_ttl is None:
            os.environ.pop("AUTH_TOKEN_TTL_SECONDS", None)
        else:
            os.environ["AUTH_TOKEN_TTL_SECONDS"] = self.previous_token_ttl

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

    def test_register_creates_user_account_and_hashed_password(self) -> None:
        with TestClient(app) as client:
            response = client.post(
                "/register",
                json={"username": "learner", "password": "password-123"},
            )

        self.assertEqual(201, response.status_code)
        payload = response.json()
        self.assertEqual("learner", payload["username"])
        self.assertEqual(0, payload["balance_minor"])
        self.assertEqual("bearer", payload["token_type"])
        self.assertTrue(payload["access_token"])

        with self._connect() as connection:
            user_row = connection.execute(
                "SELECT id, username, password_hash FROM users WHERE username = ?;",
                ("learner",),
            ).fetchone()

            self.assertIsNotNone(user_row)
            self.assertNotEqual("password-123", user_row["password_hash"])
            self.assertTrue(user_row["password_hash"].startswith("pbkdf2_sha256$"))

            account_row = connection.execute(
                "SELECT balance_minor FROM accounts WHERE user_id = ?;",
                (user_row["id"],),
            ).fetchone()
            self.assertIsNotNone(account_row)
            self.assertEqual(0, account_row["balance_minor"])

    def test_register_duplicate_username_returns_clear_error(self) -> None:
        with TestClient(app) as client:
            first = client.post(
                "/register",
                json={"username": "repeat", "password": "password-123"},
            )
            second = client.post(
                "/register",
                json={"username": "repeat", "password": "different-password"},
            )

        self.assertEqual(201, first.status_code)
        self.assertEqual(409, second.status_code)
        self.assertEqual("Username is already registered.", second.json()["detail"])

    def test_login_success_and_invalid_credentials_error(self) -> None:
        with TestClient(app) as client:
            register = client.post(
                "/register",
                json={"username": "login-user", "password": "password-123"},
            )
            ok_login = client.post(
                "/login",
                json={"username": "login-user", "password": "password-123"},
            )
            bad_login = client.post(
                "/login",
                json={"username": "login-user", "password": "wrong-pass"},
            )

        self.assertEqual(201, register.status_code)
        self.assertEqual(200, ok_login.status_code)
        self.assertEqual("bearer", ok_login.json()["token_type"])
        self.assertTrue(ok_login.json()["access_token"])

        self.assertEqual(401, bad_login.status_code)
        self.assertEqual("Invalid username or password.", bad_login.json()["detail"])

    def test_issued_token_resolves_authenticated_user_identity(self) -> None:
        with TestClient(app) as client:
            register = client.post(
                "/register",
                json={"username": "token-user", "password": "password-123"},
            )

        token = register.json()["access_token"]
        user = resolve_authenticated_user(f"Bearer {token}")

        self.assertEqual("token-user", user.username)
        self.assertGreater(user.id, 0)

        with self.assertRaises(HTTPException) as context:
            resolve_authenticated_user("Bearer not-a-valid-token")

        self.assertEqual(401, context.exception.status_code)

    def test_blank_credentials_return_clear_validation_errors(self) -> None:
        with TestClient(app) as client:
            blank_username = client.post(
                "/register",
                json={"username": "   ", "password": "password-123"},
            )
            blank_password = client.post(
                "/login",
                json={"username": "learner", "password": "   "},
            )

        self.assertEqual(400, blank_username.status_code)
        self.assertEqual("Username is required.", blank_username.json()["detail"])
        self.assertEqual(400, blank_password.status_code)
        self.assertEqual("Password is required.", blank_password.json()["detail"])


if __name__ == "__main__":
    unittest.main()
