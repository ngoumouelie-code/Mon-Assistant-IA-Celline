from __future__ import annotations

import sqlite3
from collections import Counter
from pathlib import Path
from typing import Iterable


class Learner:
    def __init__(self, db_path: str = "data/learning.db") -> None:
        self.db_path = Path(db_path).expanduser()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS user_aliases (
                alias TEXT PRIMARY KEY,
                canonical TEXT NOT NULL,
                hits INTEGER NOT NULL DEFAULT 1,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS preferred_paths (
                alias TEXT PRIMARY KEY,
                path TEXT NOT NULL,
                hits INTEGER NOT NULL DEFAULT 1,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS command_success (
                pattern TEXT PRIMARY KEY,
                successes INTEGER NOT NULL DEFAULT 0,
                failures INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS failed_commands (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                command TEXT NOT NULL,
                error TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS corrections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_command TEXT NOT NULL,
                correction TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        self.conn.commit()

    def remember_alias(self, alias: str, canonical: str) -> None:
        self._upsert("user_aliases", alias.lower().strip(), canonical.lower().strip())

    def remember_path(self, alias: str, path: str) -> None:
        self._upsert("preferred_paths", alias.lower().strip(), str(Path(path).expanduser()))

    def _upsert(self, table: str, key: str, value: str) -> None:
        value_col = "canonical" if table == "user_aliases" else "path"
        self.conn.execute(
            f"""
            INSERT INTO {table} (alias, {value_col}) VALUES (?, ?)
            ON CONFLICT(alias) DO UPDATE SET
                {value_col}=excluded.{value_col},
                hits=hits+1,
                updated_at=CURRENT_TIMESTAMP
            """,
            (key, value),
        )
        self.conn.commit()

    def normalize_text(self, text: str) -> str:
        normalized = f" {text.lower().strip()} "
        for row in self.conn.execute("SELECT alias, canonical FROM user_aliases ORDER BY hits DESC"):
            normalized = normalized.replace(f" {row['alias']} ", f" {row['canonical']} ")
        return " ".join(normalized.split())

    def resolve_path_alias(self, text: str) -> str:
        value = text.strip().strip('"').strip("'")
        row = self.conn.execute(
            "SELECT path FROM preferred_paths WHERE alias=? ORDER BY hits DESC",
            (value.lower(),),
        ).fetchone()
        if row:
            self.conn.execute("UPDATE preferred_paths SET hits=hits+1 WHERE alias=?", (value.lower(),))
            self.conn.commit()
            return row["path"]
        return value

    def record_success(self, pattern: str) -> None:
        self.conn.execute(
            """
            INSERT INTO command_success(pattern, successes) VALUES(?, 1)
            ON CONFLICT(pattern) DO UPDATE SET successes=successes+1, updated_at=CURRENT_TIMESTAMP
            """,
            (pattern,),
        )
        self.conn.commit()

    def record_failure(self, pattern: str, command: str, error: str) -> None:
        self.conn.execute(
            """
            INSERT INTO command_success(pattern, failures) VALUES(?, 1)
            ON CONFLICT(pattern) DO UPDATE SET failures=failures+1, updated_at=CURRENT_TIMESTAMP
            """,
            (pattern,),
        )
        self.conn.execute("INSERT INTO failed_commands(command, error) VALUES(?, ?)", (command, error))
        self.conn.commit()

    def record_correction(self, original: str, correction: str) -> None:
        self.conn.execute(
            "INSERT INTO corrections(original_command, correction) VALUES(?, ?)",
            (original, correction),
        )
        self.conn.commit()

    def learn_from_command(self, command: str) -> None:
        text = command.lower()
        if " veut dire " in text:
            alias, canonical = text.split(" veut dire ", 1)
            self.remember_alias(alias.replace("quand je dis", "").strip(), canonical.strip())
        if "mon dossier " in text and " est " in text:
            alias, path = text.split(" est ", 1)
            self.remember_path(alias.replace("mon dossier", "").strip(), path.strip())

    def suggest_similar(self, name: str, candidates: Iterable[Path], limit: int = 5) -> list[Path]:
        needle = name.lower()
        scored = []
        for path in candidates:
            score = sum((Counter(needle) & Counter(path.name.lower())).values())
            if needle in path.name.lower():
                score += len(needle)
            if score:
                scored.append((score, path))
        return [p for _, p in sorted(scored, reverse=True)[:limit]]

    def close(self) -> None:
        self.conn.close()
