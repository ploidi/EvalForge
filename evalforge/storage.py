"""SQLite history. Completed runs are written as indivisible snapshots."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from evalforge.rules import canonical


class Store:
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=10)
        try:
            with connection:
                connection.execute("""
                    CREATE TABLE IF NOT EXISTS runs (
                        id TEXT PRIMARY KEY,
                        created_at TEXT NOT NULL,
                        summary TEXT NOT NULL,
                        snapshot TEXT NOT NULL
                    )
                """)
                yield connection
        finally:
            connection.close()

    def save(self, run):
        run = {**run, "id": str(uuid4()), "created_at": datetime.now(timezone.utc).isoformat()}
        summary = {key: run[key] for key in ("id", "created_at", "provider", "metrics", "provenance")}
        summary["dataset"] = run["dataset"]["id"]
        summary["prompt"] = run["prompt"]["id"]
        with self.connect() as connection:
            connection.execute("INSERT INTO runs VALUES (?, ?, ?, ?)",
                               (run["id"], run["created_at"], canonical(summary), canonical(run)))
        return run

    def get(self, run_id):
        with self.connect() as connection:
            row = connection.execute("SELECT snapshot FROM runs WHERE id = ?", (run_id,)).fetchone()
        if row is None:
            raise KeyError(run_id)
        return json.loads(row[0])

    def list(self, limit=100, offset=0):
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT summary FROM runs ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?", (limit, offset)
            ).fetchall()
        return [json.loads(row[0]) for row in rows]
