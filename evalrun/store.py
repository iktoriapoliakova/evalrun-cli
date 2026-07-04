import sqlite3
from datetime import datetime, timezone
from pathlib import Path


SCHEMA = '''
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    scorer TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    passed INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL REFERENCES runs(id),
    case_id TEXT NOT NULL,
    prompt TEXT NOT NULL,
    expected TEXT NOT NULL,
    actual TEXT NOT NULL,
    score INTEGER NOT NULL CHECK (score IN (0, 1))
);
'''


class RunStore:
    '''SQLite persistence for evaluation runs and case results.'''

    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.connection = sqlite3.connect(str(self.path))
        self.connection.row_factory = sqlite3.Row
        self.connection.execute('PRAGMA foreign_keys = ON')
        self._initialize()

    def _initialize(self) -> None:
        self.connection.executescript(SCHEMA)

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> 'RunStore':
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def create_run(self, source: str, scorer: str, total: int) -> int:
        cursor = self.connection.execute(
            'INSERT INTO runs (source, scorer, started_at, total) VALUES (?, ?, ?, ?)',
            (source, scorer, _utc_now(), total),
        )
        self.connection.commit()
        return int(cursor.lastrowid)

    def add_result(self, run_id: int, case_id: str, prompt: str, expected: str, actual: str, passed: bool) -> None:
        self.connection.execute(
            'INSERT INTO results (run_id, case_id, prompt, expected, actual, score) VALUES (?, ?, ?, ?, ?, ?)',
            (run_id, case_id, prompt, expected, actual, int(passed)),
        )
        self.connection.commit()

    def complete_run(self, run_id: int, passed: int) -> None:
        self.connection.execute(
            'UPDATE runs SET finished_at = ?, passed = ? WHERE id = ?',
            (_utc_now(), passed, run_id),
        )
        self.connection.commit()

    def get_run(self, run_id: int) -> sqlite3.Row | None:
        return self.connection.execute('SELECT * FROM runs WHERE id = ?', (run_id,)).fetchone()

    def get_results(self, run_id: int) -> list[sqlite3.Row]:
        query = 'SELECT * FROM results WHERE run_id = ? ORDER BY id'
        return list(self.connection.execute(query, (run_id,)))


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='seconds')
