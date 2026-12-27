"""Small local SQLite store for SATHI settings and privacy-conscious audit events."""
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

_SETTING_DEFAULTS = {
    "voice_language": "ne-NP",
    "voice_autospeak": False,
}
_EVENT_RE = re.compile(r"^[a-z][a-z0-9_.-]{1,39}$")
_OUTCOMES = {"success", "blocked", "error"}


class LocalStateStore:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self):
        db = sqlite3.connect(self.db_path)
        db.row_factory = sqlite3.Row
        return db

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def _initialize(self):
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    outcome TEXT NOT NULL CHECK(outcome IN ('success', 'blocked', 'error')),
                    created_at TEXT NOT NULL
                )
            """)
            for key, value in _SETTING_DEFAULTS.items():
                db.execute(
                    "INSERT OR IGNORE INTO app_settings(key, value, updated_at) VALUES (?, ?, ?)",
                    (key, json.dumps(value), self._now()),
                )

    @staticmethod
    def _validate_setting(key, value):
        if key == "voice_language":
            if value not in ("ne-NP", "en-US"):
                raise ValueError("Voice language must be ne-NP or en-US.")
        elif key == "voice_autospeak":
            if type(value) is not bool:
                raise ValueError("Speak replies must be true or false.")
        else:
            raise ValueError("This setting is not editable.")
        return value

    def get_settings(self):
        with self._connect() as db:
            rows = db.execute("SELECT key, value FROM app_settings").fetchall()
        values = dict(_SETTING_DEFAULTS)
        for row in rows:
            if row["key"] in _SETTING_DEFAULTS:
                try:
                    values[row["key"]] = json.loads(row["value"])
                except (TypeError, json.JSONDecodeError):
                    pass
        return values

    def update_settings(self, changes):
        if not isinstance(changes, dict) or not changes:
            raise ValueError("Provide at least one setting to update.")
        validated = {
            key: self._validate_setting(key, value)
            for key, value in changes.items()
        }
        with self._connect() as db:
            for key, value in validated.items():
                db.execute(
                    """INSERT INTO app_settings(key, value, updated_at) VALUES (?, ?, ?)
                       ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at""",
                    (key, json.dumps(value), self._now()),
                )
        return self.get_settings()

    def add_audit_event(self, event_type, summary, outcome="success"):
        if not isinstance(event_type, str) or not _EVENT_RE.fullmatch(event_type):
            raise ValueError("Invalid audit event type.")
        if not isinstance(summary, str) or not summary.strip() or len(summary) > 120:
            raise ValueError("Audit summary must be between 1 and 120 characters.")
        if outcome not in _OUTCOMES:
            raise ValueError("Invalid audit outcome.")
        with self._connect() as db:
            cursor = db.execute(
                "INSERT INTO audit_events(event_type, summary, outcome, created_at) VALUES (?, ?, ?, ?)",
                (event_type, summary.strip(), outcome, self._now()),
            )
            return int(cursor.lastrowid)

    def list_audit_events(self, limit=50):
        limit = max(1, min(int(limit), 100))
        with self._connect() as db:
            rows = db.execute(
                """SELECT id, event_type, summary, outcome, created_at
                   FROM audit_events ORDER BY id DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]
