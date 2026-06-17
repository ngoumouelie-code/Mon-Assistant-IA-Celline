from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

logger = logging.getLogger(__name__)


class Learner:
    def __init__(self, db_path: str = "learning.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True) if self.db_path.parent != Path(".") else None
        self._init_db()
        self.aliases = self.get_aliases()
        self.preferred_paths = self.get_preferred_paths()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS user_aliases (
                    alias TEXT PRIMARY KEY,
                    target TEXT NOT NULL,
                    usage_count INTEGER DEFAULT 1
                );
                CREATE TABLE IF NOT EXISTS preferred_paths (
                    alias TEXT PRIMARY KEY,
                    path TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS command_stats (
                    command_type TEXT,
                    command_text TEXT,
                    success_count INTEGER DEFAULT 0,
                    fail_count INTEGER DEFAULT 0,
                    PRIMARY KEY (command_type, command_text)
                );
                CREATE TABLE IF NOT EXISTS corrections (
                    original TEXT,
                    corrected TEXT,
                    context TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

    def add_alias(self, alias: str, target: str) -> None:
        alias, target = alias.lower().strip(), target.lower().strip()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO user_aliases(alias, target, usage_count) VALUES(?, ?, 1)
                ON CONFLICT(alias) DO UPDATE SET target=excluded.target, usage_count=usage_count+1
                """,
                (alias, target),
            )
        self.aliases[alias] = target

    def add_preferred_path(self, alias: str, path: str) -> None:
        alias = alias.lower().strip()
        resolved = str(Path(path).expanduser())
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO preferred_paths(alias, path) VALUES(?, ?) ON CONFLICT(alias) DO UPDATE SET path=excluded.path",
                (alias, resolved),
            )
        self.preferred_paths[alias] = resolved

    def get_aliases(self) -> dict[str, str]:
        with self._connect() as conn:
            return dict(conn.execute("SELECT alias, target FROM user_aliases").fetchall())

    def get_preferred_paths(self) -> dict[str, str]:
        with self._connect() as conn:
            return dict(conn.execute("SELECT alias, path FROM preferred_paths").fetchall())

    def remove_alias(self, alias: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM user_aliases WHERE alias = ?", (alias.lower().strip(),))
        self.aliases = self.get_aliases()
        return cur.rowcount > 0

    def remove_preferred_path(self, alias: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM preferred_paths WHERE alias = ?", (alias.lower().strip(),))
        self.preferred_paths = self.get_preferred_paths()
        return cur.rowcount > 0

    def memory_summary(self) -> str:
        aliases = self.get_aliases()
        paths = self.get_preferred_paths()
        with self._connect() as conn:
            stats = conn.execute("SELECT COUNT(*), COALESCE(SUM(success_count), 0), COALESCE(SUM(fail_count), 0) FROM command_stats").fetchone()
        return (
            f"Mémoire : {len(aliases)} alias, {len(paths)} chemins préférés, "
            f"{stats[1]} succès et {stats[2]} échecs enregistrés."
        )

    def stats_summary(self, limit: int = 5) -> str:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT command_text, success_count, fail_count FROM command_stats
                ORDER BY success_count DESC, fail_count ASC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        if not rows:
            return "Aucune statistique de commande pour le moment."
        return "Commandes fréquentes : " + " ; ".join(f"{cmd} ({ok} succès, {ko} échecs)" for cmd, ok, ko in rows)

    def improve_command(self, command: str) -> str:
        improved = f" {command.lower().strip()} "
        for alias, target in sorted(self.aliases.items(), key=lambda item: len(item[0]), reverse=True):
            improved = improved.replace(f" {alias} ", f" {target} ")
        return " ".join(improved.split())

    def record_success(self, command_type: str, command_text: str) -> None:
        self._record(command_type, command_text, "success_count")

    def record_failure(self, command_type: str, command_text: str) -> None:
        self._record(command_type, command_text, "fail_count")

    def _record(self, command_type: str, command_text: str, field: str) -> None:
        with self._connect() as conn:
            conn.execute(
                f"""
                INSERT INTO command_stats(command_type, command_text, {field}) VALUES(?, ?, 1)
                ON CONFLICT(command_type, command_text) DO UPDATE SET {field}={field}+1
                """,
                (command_type, command_text[:500]),
            )

    def record_correction(self, original: str, corrected: str, context: str = "") -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO corrections(original, corrected, context) VALUES(?, ?, ?)",
                (original, corrected, context),
            )

    def suggest_alternative(self, failed_command: str) -> str | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT command_text FROM command_stats
                WHERE success_count > fail_count
                ORDER BY success_count DESC LIMIT 1
                """
            ).fetchone()
        return f"Essayez une formulation comme : {row[0]}" if row else None
