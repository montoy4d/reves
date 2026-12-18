"""Base de datos SQLite cifrada con SQLCipher."""

from pathlib import Path

try:
    import sqlcipher3 as _driver
except ImportError as exc:  # pragma: no cover
    raise RuntimeError("Falta sqlcipher3: reinstala Reves") from exc

SCHEMA_VERSION = 2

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
    2: """
    CREATE TABLE projects (
        id               TEXT PRIMARY KEY,
        code             TEXT NOT NULL,
        name             TEXT NOT NULL,
        kind             TEXT NOT NULL,
        service          TEXT NOT NULL DEFAULT '',
        stage            TEXT NOT NULL,
        company          TEXT NOT NULL DEFAULT '',
        contact_name     TEXT NOT NULL DEFAULT '',
        contact_role     TEXT NOT NULL DEFAULT '',
        contact_email    TEXT NOT NULL DEFAULT '',
        contact_phone    TEXT NOT NULL DEFAULT '',
        emergency        TEXT NOT NULL DEFAULT '',
        start_date       TEXT,
        end_date         TEXT,
        report_date      TEXT,
        retest_enabled   INTEGER NOT NULL DEFAULT 0,
        retest_days      INTEGER NOT NULL DEFAULT 30,
        description      TEXT NOT NULL DEFAULT '',
        archived         INTEGER NOT NULL DEFAULT 0,
        created_at       TEXT NOT NULL,
        updated_at       TEXT NOT NULL
    );
    CREATE TABLE stage_events (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id  TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
        stage       TEXT NOT NULL,
        ts          TEXT NOT NULL
    );
    CREATE TABLE scope_items (
        id          TEXT PRIMARY KEY,
        project_id  TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
        value       TEXT NOT NULL,
        kind        TEXT NOT NULL,
        env         TEXT NOT NULL DEFAULT '',
        in_scope    INTEGER NOT NULL DEFAULT 1,
        notes       TEXT NOT NULL DEFAULT '',
        position    INTEGER NOT NULL DEFAULT 0,
        created_at  TEXT NOT NULL
    );
    CREATE TABLE scope_rules (
        id          TEXT PRIMARY KEY,
        project_id  TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
        kind        TEXT NOT NULL,
        label       TEXT NOT NULL DEFAULT '',
        value       TEXT NOT NULL,
        position    INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE files (
        id          TEXT PRIMARY KEY,
        name        TEXT NOT NULL,
        mime        TEXT NOT NULL,
        size        INTEGER NOT NULL,
        sha256      TEXT NOT NULL,
        created_at  TEXT NOT NULL
    );
    CREATE TABLE documents (
        id           TEXT PRIMARY KEY,
        project_id   TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
        file_id      TEXT REFERENCES files(id),
        title        TEXT NOT NULL,
        kind         TEXT NOT NULL,
        status       TEXT NOT NULL,
        doc_date     TEXT,
        valid_until  TEXT,
        created_at   TEXT NOT NULL,
        updated_at   TEXT NOT NULL
    );
    CREATE INDEX ix_scope_project ON scope_items(project_id);
    CREATE INDEX ix_rules_project ON scope_rules(project_id);
    CREATE INDEX ix_docs_project ON documents(project_id);
    CREATE INDEX ix_stage_project ON stage_events(project_id)
    """,
}


class DatabaseError(Exception):
    pass


def rows(cur) -> list[dict]:
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]


def row(cur) -> dict | None:
    out = rows(cur)
    return out[0] if out else None


def open_db(path: Path, key: bytes | bytearray, before_migrate=None):
    con = _driver.connect(str(path), check_same_thread=False, isolation_level=None)
    con.execute(f"PRAGMA key = \"x'{bytes(key).hex()}'\"")
    try:
        con.execute("SELECT count(*) FROM sqlite_master").fetchone()
    except Exception as exc:
        con.close()
        raise DatabaseError("no se pudo abrir la base de datos cifrada") from exc
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = DELETE")
    current = con.execute("PRAGMA user_version").fetchone()[0]
    if 0 < current < SCHEMA_VERSION and before_migrate:
        before_migrate(current)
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


__all__ = ["open_db", "get_setting", "set_setting", "audit", "rows", "row", "DatabaseError"]
