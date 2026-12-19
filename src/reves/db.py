"""Base de datos SQLite cifrada con SQLCipher."""

from pathlib import Path

try:
    import sqlcipher3 as _driver
except ImportError as exc:  # pragma: no cover
    raise RuntimeError("Falta sqlcipher3: reinstala Reves") from exc

SCHEMA_VERSION = 6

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
    3: """
    CREATE TABLE catalog (
        id        TEXT NOT NULL,
        kind      TEXT NOT NULL,
        name      TEXT NOT NULL,
        color     TEXT NOT NULL DEFAULT '',
        grp       TEXT NOT NULL DEFAULT '',
        required  INTEGER NOT NULL DEFAULT 0,
        expires   INTEGER NOT NULL DEFAULT 0,
        position  INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (kind, id)
    );
    INSERT INTO catalog(id, kind, name, grp, required, expires, position) VALUES
        ('nda', 'doc_type', 'NDA', 'legal', 1, 0, 1),
        ('propuesta', 'doc_type', 'Propuesta', 'legal', 0, 0, 2),
        ('alcance', 'doc_type', 'Alcance', 'legal', 1, 0, 3),
        ('autorizacion', 'doc_type', 'Autorización', 'legal', 1, 1, 4),
        ('anexo', 'doc_type', 'Anexo', 'anexo', 0, 0, 5),
        ('otro', 'doc_type', 'Otro', 'otro', 0, 0, 6);
    INSERT INTO catalog(id, kind, name, color, position) VALUES
        ('web', 'asset_type', 'Web', '#6b8afd', 1),
        ('api', 'asset_type', 'API', '#b07cf0', 2),
        ('dominio', 'asset_type', 'Dominio', '#4fb3d9', 3),
        ('ip', 'asset_type', 'IP', '#3fbf86', 4),
        ('rango', 'asset_type', 'Rango', '#3fa37a', 5),
        ('movil', 'asset_type', 'Móvil', '#e8a33d', 6),
        ('otro', 'asset_type', 'Otro', '#a5a5ad', 7);
    INSERT INTO catalog(id, kind, name, position) VALUES
        ('env-prod', 'env', 'Producción', 1),
        ('env-pruebas', 'env', 'Pruebas', 2),
        ('env-dev', 'env', 'Desarrollo', 3)
    """,
    4: """
    ALTER TABLE projects ADD COLUMN client_type TEXT NOT NULL DEFAULT 'empresa';
    ALTER TABLE projects ADD COLUMN location TEXT NOT NULL DEFAULT ''
    """,
    5: """
    ALTER TABLE projects ADD COLUMN practice_type TEXT NOT NULL DEFAULT '';
    ALTER TABLE projects ADD COLUMN platform TEXT NOT NULL DEFAULT '';
    ALTER TABLE projects ADD COLUMN program_url TEXT NOT NULL DEFAULT '';
    ALTER TABLE projects ADD COLUMN program_type TEXT NOT NULL DEFAULT '';
    ALTER TABLE projects ADD COLUMN program_private INTEGER NOT NULL DEFAULT 0;
    ALTER TABLE projects ADD COLUMN difficulty TEXT NOT NULL DEFAULT '';
    ALTER TABLE projects ADD COLUMN os_name TEXT NOT NULL DEFAULT '';
    ALTER TABLE projects ADD COLUMN flag_user INTEGER NOT NULL DEFAULT 0;
    ALTER TABLE projects ADD COLUMN flag_root INTEGER NOT NULL DEFAULT 0;
    ALTER TABLE projects ADD COLUMN team TEXT NOT NULL DEFAULT '';
    ALTER TABLE projects ADD COLUMN ranking TEXT NOT NULL DEFAULT '';
    UPDATE projects SET practice_type = CASE kind WHEN 'laboratorio' THEN 'laboratorio'
        WHEN 'ctf' THEN 'ctf' ELSE 'entorno' END, kind = 'practica'
        WHERE kind IN ('laboratorio', 'ctf', 'propio');
    UPDATE stage_events SET stage = CASE stage WHEN 'ejecucion' THEN 'explotacion'
        WHEN 'informe' THEN 'escalada' ELSE stage END
        WHERE project_id IN (SELECT id FROM projects WHERE practice_type = 'laboratorio');
    UPDATE stage_events SET stage = CASE stage WHEN 'ejecucion' THEN 'competencia'
        WHEN 'informe' THEN 'writeups' ELSE stage END
        WHERE project_id IN (SELECT id FROM projects WHERE practice_type = 'ctf');
    UPDATE stage_events SET stage = CASE stage WHEN 'ejecucion' THEN 'pruebas'
        WHEN 'informe' THEN 'remediacion' ELSE stage END
        WHERE project_id IN (SELECT id FROM projects WHERE practice_type = 'entorno');
    UPDATE projects SET stage = CASE stage WHEN 'ejecucion' THEN 'explotacion'
        WHEN 'informe' THEN 'escalada' ELSE stage END WHERE practice_type = 'laboratorio';
    UPDATE projects SET stage = CASE stage WHEN 'ejecucion' THEN 'competencia'
        WHEN 'informe' THEN 'writeups' ELSE stage END WHERE practice_type = 'ctf';
    UPDATE projects SET stage = CASE stage WHEN 'ejecucion' THEN 'pruebas'
        WHEN 'informe' THEN 'remediacion' ELSE stage END WHERE practice_type = 'entorno';
    CREATE TABLE bb_reports (
        id            TEXT PRIMARY KEY,
        project_id    TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
        title         TEXT NOT NULL,
        asset         TEXT NOT NULL DEFAULT '',
        weakness      TEXT NOT NULL DEFAULT '',
        severity      TEXT NOT NULL DEFAULT 'media',
        cvss          TEXT NOT NULL DEFAULT '',
        report_ref    TEXT NOT NULL DEFAULT '',
        report_url    TEXT NOT NULL DEFAULT '',
        status        TEXT NOT NULL DEFAULT 'borrador',
        duplicate_of  TEXT NOT NULL DEFAULT '',
        submitted_at  TEXT,
        bounty        REAL NOT NULL DEFAULT 0,
        currency      TEXT NOT NULL DEFAULT 'USD',
        paid          INTEGER NOT NULL DEFAULT 0,
        paid_at       TEXT,
        notes         TEXT NOT NULL DEFAULT '',
        created_at    TEXT NOT NULL,
        updated_at    TEXT NOT NULL
    );
    CREATE INDEX ix_bb_project ON bb_reports(project_id);
    INSERT INTO catalog(id, kind, name, grp, position) VALUES
        ('hackerone', 'platform', 'HackerOne', 'bugbounty', 1),
        ('bugcrowd', 'platform', 'Bugcrowd', 'bugbounty', 2),
        ('intigriti', 'platform', 'Intigriti', 'bugbounty', 3),
        ('yeswehack', 'platform', 'YesWeHack', 'bugbounty', 4),
        ('hackenproof', 'platform', 'HackenProof', 'bugbounty', 5),
        ('htb', 'platform', 'Hack The Box', 'practica', 6),
        ('thm', 'platform', 'TryHackMe', 'practica', 7),
        ('portswigger', 'platform', 'PortSwigger Academy', 'practica', 8),
        ('picoctf', 'platform', 'picoCTF', 'practica', 9),
        ('vulnhub', 'platform', 'VulnHub', 'practica', 10)
    """,
    6: """
    CREATE TABLE notes (
        id          TEXT PRIMARY KEY,
        project_id  TEXT REFERENCES projects(id) ON DELETE CASCADE,
        kind        TEXT NOT NULL DEFAULT 'nota',
        title       TEXT NOT NULL,
        body        TEXT NOT NULL DEFAULT '',
        pinned      INTEGER NOT NULL DEFAULT 0,
        created_at  TEXT NOT NULL,
        updated_at  TEXT NOT NULL
    );
    CREATE INDEX ix_notes_project ON notes(project_id);
    CREATE TABLE note_assets (
        file_id  TEXT PRIMARY KEY REFERENCES files(id),
        note_id  TEXT NOT NULL REFERENCES notes(id) ON DELETE CASCADE
    );
    CREATE TABLE log_ips (
        id          TEXT PRIMARY KEY,
        project_id  TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
        ip          TEXT NOT NULL,
        label       TEXT NOT NULL DEFAULT ''
    );
    CREATE TABLE log_sessions (
        id          TEXT PRIMARY KEY,
        project_id  TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
        started_at  TEXT NOT NULL,
        ended_at    TEXT
    );
    CREATE TABLE log_entries (
        id          TEXT PRIMARY KEY,
        project_id  TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
        session_id  TEXT REFERENCES log_sessions(id) ON DELETE SET NULL,
        ts          TEXT NOT NULL,
        source_ip   TEXT NOT NULL DEFAULT '',
        target      TEXT NOT NULL DEFAULT '',
        tool        TEXT NOT NULL DEFAULT '',
        activity    TEXT NOT NULL,
        result      TEXT NOT NULL DEFAULT '',
        scope_state TEXT NOT NULL DEFAULT '',
        edited      INTEGER NOT NULL DEFAULT 0,
        created_at  TEXT NOT NULL
    );
    CREATE INDEX ix_log_project ON log_entries(project_id, ts)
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
