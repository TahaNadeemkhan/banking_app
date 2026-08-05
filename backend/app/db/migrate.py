from pathlib import Path

from app.db.config import get_database_path
from app.db.connection import connect_sqlite


MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


def _ensure_migrations_table(connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version TEXT PRIMARY KEY,
            applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    connection.commit()


def _get_applied_versions(connection) -> set[str]:
    rows = connection.execute("SELECT version FROM schema_migrations;").fetchall()
    return {row[0] for row in rows}


def _iter_migration_files() -> list[Path]:
    return sorted(MIGRATIONS_DIR.glob("*.sql"), key=lambda path: path.name)


def apply_migrations() -> Path:
    database_path = get_database_path()

    connection = connect_sqlite(database_path)
    try:
        _ensure_migrations_table(connection)
        applied_versions = _get_applied_versions(connection)

        for migration_file in _iter_migration_files():
            version = migration_file.name
            if version in applied_versions:
                continue

            sql = migration_file.read_text(encoding="utf-8")
            connection.executescript(sql)
            connection.execute(
                "INSERT INTO schema_migrations(version) VALUES (?);", (version,)
            )
            connection.commit()
    finally:
        connection.close()

    return database_path
