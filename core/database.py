import os
import sqlite3
import datetime
import logging
from typing import Optional, List, Dict, Any

logger = logging.getLogger("IchibanKujiMonitor.Database")

class Database:
    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            data_dir = os.path.join(base_dir, "data")
            os.makedirs(data_dir, exist_ok=True)
            db_path = os.path.join(data_dir, "monitor.db")
        self.db_path = db_path
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS items (
                    url TEXT PRIMARY KEY,
                    site TEXT,
                    title TEXT,
                    price INTEGER,
                    detected_at TIMESTAMP,
                    notified_at TIMESTAMP
                )
            """)
            conn.commit()

    def is_seen(self, url: str) -> bool:
        """Check if an item URL has already been recorded."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM items WHERE url = ?", (url,))
            return cursor.fetchone() is not None

    def record_item(self, url: str, site: str, title: str, price: Optional[int] = None) -> bool:
        """Record a new item and mark as notified. Returns True if newly inserted, False if already existed."""
        now = datetime.datetime.now().isoformat()
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO items (url, site, title, price, detected_at, notified_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (url, site, title, price, now, now))
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            return False
        except Exception as e:
            logger.error(f"Error inserting item {url}: {e}")
            return False

    def get_recent_items(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recent recorded items."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT url, site, title, price, detected_at, notified_at
                FROM items
                ORDER BY detected_at DESC
                LIMIT ?
            """, (limit,))
            return [dict(row) for row in cursor.fetchall()]
