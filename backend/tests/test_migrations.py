import os
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from app.db.migrate import apply_migrations


class MigrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test-banking.sqlite3"
        self.previous_database_path = os.environ.get("DATABASE_PATH")
        os.environ["DATABASE_PATH"] = str(self.database_path)

        apply_migrations()

    def tearDown(self) -> None:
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

    def test_creates_core_tables_and_migration_history(self) -> None:
        with self._connect() as connection:
            table_names = {
                row["name"]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table';"
                )
            }

            self.assertTrue({"users", "accounts", "transactions", "schema_migrations"}.issubset(table_names))

            applied = connection.execute("SELECT version FROM schema_migrations;").fetchall()
            self.assertEqual(["0001_initial_schema.sql"], [row[0] for row in applied])

    def test_enforces_foreign_keys(self) -> None:
        with self._connect() as connection:
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    "INSERT INTO accounts(user_id, balance_minor) VALUES (?, ?);",
                    (9999, 0),
                )

    def test_transactions_include_required_columns(self) -> None:
        with self._connect() as connection:
            columns = {
                row["name"] for row in connection.execute("PRAGMA table_info(transactions);")
            }

            self.assertTrue(
                {
                    "action_type",
                    "amount_minor",
                    "created_at",
                    "recipient_reference",
                }.issubset(columns)
            )

    def test_transaction_rows_are_immutable(self) -> None:
        with self._connect() as connection:
            user_id = connection.execute(
                "INSERT INTO users(username, password_hash) VALUES (?, ?);",
                ("learner", "hash"),
            ).lastrowid
            account_id = connection.execute(
                "INSERT INTO accounts(user_id, balance_minor) VALUES (?, ?);",
                (user_id, 5000),
            ).lastrowid
            transaction_id = connection.execute(
                "INSERT INTO transactions(account_id, action_type, amount_minor) VALUES (?, ?, ?);",
                (account_id, "deposit", 1000),
            ).lastrowid

            with self.assertRaises(sqlite3.DatabaseError):
                connection.execute(
                    "UPDATE transactions SET amount_minor = ? WHERE id = ?;",
                    (2000, transaction_id),
                )

            with self.assertRaises(sqlite3.DatabaseError):
                connection.execute(
                    "DELETE FROM transactions WHERE id = ?;",
                    (transaction_id,),
                )

    def test_supports_balance_and_ordered_history_queries(self) -> None:
        with self._connect() as connection:
            user_id = connection.execute(
                "INSERT INTO users(username, password_hash) VALUES (?, ?);",
                ("learner-query", "hash"),
            ).lastrowid
            account_id = connection.execute(
                "INSERT INTO accounts(user_id, balance_minor) VALUES (?, ?);",
                (user_id, 10000),
            ).lastrowid
            first_id = connection.execute(
                "INSERT INTO transactions(account_id, action_type, amount_minor) VALUES (?, ?, ?);",
                (account_id, "deposit", 2500),
            ).lastrowid
            second_id = connection.execute(
                "INSERT INTO transactions(account_id, action_type, amount_minor) VALUES (?, ?, ?);",
                (account_id, "withdraw", 500),
            ).lastrowid

            balance_minor = connection.execute(
                "SELECT balance_minor FROM accounts WHERE user_id = ?;",
                (user_id,),
            ).fetchone()["balance_minor"]
            self.assertEqual(10000, balance_minor)

            history_ids = [
                row["id"]
                for row in connection.execute(
                    """
                    SELECT t.id
                    FROM transactions AS t
                    INNER JOIN accounts AS a ON a.id = t.account_id
                    WHERE a.user_id = ?
                    ORDER BY t.created_at DESC, t.id DESC;
                    """,
                    (user_id,),
                ).fetchall()
            ]

            self.assertEqual([second_id, first_id], history_ids)

    def test_migrations_are_idempotent(self) -> None:
        apply_migrations()

        with self._connect() as connection:
            migration_count = connection.execute(
                "SELECT COUNT(*) AS total FROM schema_migrations;"
            ).fetchone()["total"]
            self.assertEqual(1, migration_count)


if __name__ == "__main__":
    unittest.main()
