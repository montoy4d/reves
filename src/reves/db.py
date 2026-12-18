"""Base de datos SQLite cifrada con SQLCipher."""

from pathlib import Path

try:
    import sqlcipher3 as _driver
except ImportError as exc:  # pragma: no cover
    raise RuntimeError("Falta sqlcipher3: reinstala Reves") from exc

SCHEMA_VERSION = 1

MIGRATIONS: dict[int, str] = {
    1: """
    CREATE TABLE settings (
        key   TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );
    CREATE TABLE audit_events (
        id     INTEGER PRIMARY KEY AUTOINCREMENT,
        ts     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
        kind   TEXT NOT NULL,
        detail TEXT NOT NULL DEFAULT ''
    );
    """,
}


class DatabaseError(Exception):
    pass


def open_db(path: Path, key: bytes | bytearray):
    con = _driver.connect(str(path), check_same_thread=False, isolation_level=None)
    con.execute(f"PRAGMA key = \"x'{bytes(key).hex()}'\"")
    try:
        con.execute("SELECT count(*) FROM sqlite_master").fetchone()
    except Exception as exc:
        con.close()
        raise DatabaseError("no se pudo abrir la base de datos cifrada") from exc
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = DELETE")
    migrate(con)
    return con


def migrate(con) -> None:
    current = con.execute("PRAGMA user_version").fetchone()[0]
    for version in range(current + 1, SCHEMA_VERSION + 1):
        con.execute("BEGIN")
        try:
            for stmt in [s for s in MIGRATIONS[version].split(";") if s.strip()]:
                con.execute(stmt)
            con.execute(f"PRAGMA user_version = {version}")
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise


def get_setting(con, key: str, default: str | None = None) -> str | None:
    row = con.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row[0] if row else default


def set_setting(con, key: str, value: str) -> None:
    con.execute(
        "INSERT INTO settings(key, value) VALUES(?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )


def audit(con, kind: str, detail: str = "") -> None:
    con.execute("INSERT INTO audit_events(kind, detail) VALUES(?, ?)", (kind, detail))


__all__ = ["open_db", "get_setting", "set_setting", "audit", "DatabaseError"]
