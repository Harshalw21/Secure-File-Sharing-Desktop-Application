"""SQLite database helper for storing file encryption and decryption history.

User registration and database authentication have been removed; only file
operation history (without passwords) is stored locally.
"""

from datetime import datetime
import sqlite3


class Database:
    """Handles SQLite storage for the My Files history table."""

    def __init__(self, db_path="secure_files.db"):
        self.db_path = db_path
        self.create_tables()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def create_tables(self):
        """Create the files history table and ensure expected columns exist."""
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    action_date TEXT NOT NULL,
                    status TEXT NOT NULL
                )
                """
            )
            # Upgrade older schema smoothly if an existing DB lacks 'operation'
            cols = [
                row[1] for row in conn.execute("PRAGMA table_info(files)").fetchall()
            ]
            if "operation" not in cols:
                conn.execute(
                    "ALTER TABLE files ADD COLUMN operation TEXT NOT NULL DEFAULT 'Encrypted'"
                )

    def add_file_record(self, username, filename, operation, status):
        """Save a file operation record (never stores any password)."""
        action_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO files (username, filename, operation, action_date, status)
                VALUES (?, ?, ?, ?, ?)
                """,
                (username or "User", filename, operation, action_date, status),
            )

    def get_all_files(self):
        """Return all file history rows (filename, operation, date/time, status)."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT filename, operation, action_date, status
                FROM files
                ORDER BY id DESC
                """
            ).fetchall()
        return rows

    def clear_history(self):
        """Delete all saved file history records."""
        with self._connect() as conn:
            conn.execute("DELETE FROM files")
