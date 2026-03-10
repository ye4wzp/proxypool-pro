"""
SQLite-based proxy storage - no external dependencies required
"""

import sqlite3
import time
import threading
import random
from contextlib import contextmanager
from . import config


class ProxyStorage:
    """Thread-safe SQLite proxy storage with quality scoring"""

    def __init__(self, db_path=None):
        self.db_path = db_path or config.DB_PATH
        self._local = threading.local()
        self._init_db()

    def _get_conn(self):
        """Get thread-local database connection"""
        if not hasattr(self._local, 'conn') or self._local.conn is None:
            self._local.conn = sqlite3.connect(self.db_path)
            self._local.conn.row_factory = sqlite3.Row
            self._local.conn.execute("PRAGMA journal_mode=WAL")
        return self._local.conn

    @contextmanager
    def _cursor(self):
        """Context manager for database cursor"""
        conn = self._get_conn()
        cursor = conn.cursor()
        try:
            yield cursor
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    def _init_db(self):
        """Initialize database tables"""
        with self._cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS proxies (
                    proxy TEXT PRIMARY KEY,
                    protocol TEXT DEFAULT 'http',
                    score INTEGER DEFAULT 50,
                    speed REAL DEFAULT 0,
                    anonymity TEXT DEFAULT 'unknown',
                    last_check REAL DEFAULT 0,
                    last_success REAL DEFAULT 0,
                    success_count INTEGER DEFAULT 0,
                    fail_count INTEGER DEFAULT 0,
                    created_at REAL DEFAULT 0,
                    source TEXT DEFAULT 'unknown'
                )
            """)
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_score ON proxies(score DESC)
            """)

    def add(self, proxy: str, protocol: str = "http", source: str = "unknown") -> bool:
        """Add a new proxy to the pool"""
        try:
            with self._cursor() as cur:
                cur.execute("""
                    INSERT OR IGNORE INTO proxies (proxy, protocol, score, created_at, source)
                    VALUES (?, ?, ?, ?, ?)
                """, (proxy, protocol, config.INITIAL_SCORE, time.time(), source))
                return cur.rowcount > 0
        except Exception:
            return False

    def get_random(self, protocol: str = None) -> dict | None:
        """Get a random proxy weighted by score"""
        with self._cursor() as cur:
            if protocol:
                cur.execute("""
                    SELECT * FROM proxies WHERE score > ? AND protocol = ?
                    ORDER BY score DESC LIMIT 20
                """, (config.MIN_SCORE, protocol))
            else:
                cur.execute("""
                    SELECT * FROM proxies WHERE score > ?
                    ORDER BY score DESC LIMIT 20
                """, (config.MIN_SCORE,))
            rows = cur.fetchall()
            if not rows:
                return None
            # Weight by score - higher score = more likely to be selected
            row = random.choice(rows[:min(5, len(rows))])
            return dict(row)

    def get_all(self, protocol: str = None) -> list:
        """Get all proxies above minimum score"""
        with self._cursor() as cur:
            if protocol:
                cur.execute("""
                    SELECT * FROM proxies WHERE score > ? AND protocol = ?
                    ORDER BY score DESC
                """, (config.MIN_SCORE, protocol))
            else:
                cur.execute("""
                    SELECT * FROM proxies WHERE score > ?
                    ORDER BY score DESC
                """, (config.MIN_SCORE,))
            return [dict(row) for row in cur.fetchall()]

    def get_all_for_validation(self) -> list:
        """Get all proxies for validation (including low score)"""
        with self._cursor() as cur:
            cur.execute("SELECT * FROM proxies ORDER BY last_check ASC")
            return [dict(row) for row in cur.fetchall()]

    def update_score(self, proxy: str, success: bool, speed: float = 0, anonymity: str = None):
        """Update proxy score based on validation result"""
        with self._cursor() as cur:
            if success:
                cur.execute("""
                    UPDATE proxies SET
                        score = MIN(score + ?, ?),
                        speed = ?,
                        anonymity = COALESCE(?, anonymity),
                        last_check = ?,
                        last_success = ?,
                        success_count = success_count + 1
                    WHERE proxy = ?
                """, (config.SCORE_INCREMENT, config.MAX_SCORE, speed,
                      anonymity, time.time(), time.time(), proxy))
            else:
                cur.execute("""
                    UPDATE proxies SET
                        score = MAX(score - ?, ?),
                        last_check = ?,
                        fail_count = fail_count + 1
                    WHERE proxy = ?
                """, (config.SCORE_DECREMENT, config.MIN_SCORE - 10,
                      time.time(), proxy))

    def delete(self, proxy: str) -> bool:
        """Delete a proxy"""
        with self._cursor() as cur:
            cur.execute("DELETE FROM proxies WHERE proxy = ?", (proxy,))
            return cur.rowcount > 0

    def cleanup(self):
        """Remove dead proxies (score below minimum)"""
        with self._cursor() as cur:
            cur.execute("DELETE FROM proxies WHERE score < ?", (config.MIN_SCORE,))
            return cur.rowcount

    def count(self) -> dict:
        """Get proxy counts by protocol"""
        with self._cursor() as cur:
            cur.execute("""
                SELECT protocol, COUNT(*) as cnt,
                       AVG(score) as avg_score
                FROM proxies WHERE score > ?
                GROUP BY protocol
            """, (config.MIN_SCORE,))
            rows = cur.fetchall()
            result = {"total": 0, "protocols": {}}
            for row in rows:
                result["protocols"][row["protocol"]] = {
                    "count": row["cnt"],
                    "avg_score": round(row["avg_score"], 1)
                }
                result["total"] += row["cnt"]
            return result

    def exists(self, proxy: str) -> bool:
        """Check if a proxy exists"""
        with self._cursor() as cur:
            cur.execute("SELECT 1 FROM proxies WHERE proxy = ?", (proxy,))
            return cur.fetchone() is not None
