"""
Database module - SQLite operations for tracking videos, trends, and state.
"""

import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
from loguru import logger

from src.config import settings


class Database:
    """SQLite database manager for the automation system."""

    def __init__(self, db_path: str = settings.db_path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_tables()
        logger.info(f"Database initialized at {self.db_path}")

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init_tables(self):
        """Create tables if they don't exist."""
        with self._get_conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS videos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    video_id TEXT UNIQUE,
                    title TEXT NOT NULL,
                    description TEXT,
                    niche TEXT,
                    video_type TEXT DEFAULT 'long',
                    status TEXT DEFAULT 'pending',
                    file_path TEXT,
                    thumbnail_path TEXT,
                    duration_seconds INTEGER,
                    views INTEGER DEFAULT 0,
                    likes INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    uploaded_at TIMESTAMP,
                    scheduled_for TIMESTAMP,
                    error_message TEXT
                );

                CREATE TABLE IF NOT EXISTS trends (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    video_id TEXT,
                    title TEXT,
                    channel TEXT,
                    views INTEGER,
                    category TEXT,
                    region TEXT,
                    keywords TEXT,
                    analyzed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS daily_stats (
                    date TEXT PRIMARY KEY,
                    videos_generated INTEGER DEFAULT 0,
                    videos_uploaded INTEGER DEFAULT 0,
                    errors INTEGER DEFAULT 0,
                    api_calls INTEGER DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS content_queue (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT,
                    script TEXT,
                    description TEXT,
                    hashtags TEXT,
                    tags TEXT,
                    status TEXT DEFAULT 'pending',
                    priority INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    processed_at TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS system_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    level TEXT,
                    module TEXT,
                    message TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

    def add_video(
        self,
        title: str,
        description: str = "",
        niche: str = "",
        video_type: str = "long",
        file_path: str = "",
        thumbnail_path: str = "",
        duration_seconds: int = 0,
        scheduled_for: Optional[datetime] = None,
    ) -> int:
        """Add a new video record."""
        with self._get_conn() as conn:
            cursor = conn.execute(
                """
                INSERT INTO videos (title, description, niche, video_type, file_path, thumbnail_path, duration_seconds, scheduled_for)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (title, description, niche, video_type, file_path, thumbnail_path, duration_seconds, scheduled_for),
            )
            return cursor.lastrowid

    def update_video_status(self, video_id: int, status: str, error_message: str = ""):
        """Update video status."""
        with self._get_conn() as conn:
            conn.execute(
                "UPDATE videos SET status = ?, error_message = ? WHERE id = ?",
                (status, error_message, video_id),
            )

    def update_video_youtube_id(self, video_id: int, youtube_id: str):
        """Update YouTube video ID after upload."""
        with self._get_conn() as conn:
            conn.execute(
                "UPDATE videos SET video_id = ?, status = 'uploaded', uploaded_at = CURRENT_TIMESTAMP WHERE id = ?",
                (youtube_id, video_id),
            )

    def get_videos_by_status(self, status: str, limit: int = 10) -> list[dict]:
        """Get videos by status."""
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM videos WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                (status, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    def add_trend(self, trend_data: dict):
        """Add a trend record."""
        with self._get_conn() as conn:
            conn.execute(
                """
                INSERT INTO trends (video_id, title, channel, views, category, region, keywords)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    trend_data.get("video_id"),
                    trend_data.get("title"),
                    trend_data.get("channel"),
                    trend_data.get("views", 0),
                    trend_data.get("category"),
                    trend_data.get("region"),
                    json.dumps(trend_data.get("keywords", [])),
                ),
            )

    def get_recent_trends(self, hours: int = 24, limit: int = 50) -> list[dict]:
        """Get recent trends."""
        cutoff = datetime.now() - timedelta(hours=hours)
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM trends WHERE analyzed_at > ? ORDER BY views DESC LIMIT ?",
                (cutoff.isoformat(), limit),
            ).fetchall()
            return [dict(r) for r in rows]

    def increment_daily_stat(self, stat: str, value: int = 1):
        """Increment a daily statistic."""
        today = datetime.now().strftime("%Y-%m-%d")
        with self._get_conn() as conn:
            conn.execute(
                """
                INSERT INTO daily_stats (date, videos_generated, videos_uploaded, errors, api_calls)
                VALUES (?, 0, 0, 0, 0)
                ON CONFLICT(date) DO NOTHING
                """,
                (today,),
            )
            conn.execute(
                f"UPDATE daily_stats SET {stat} = {stat} + ? WHERE date = ?",
                (value, today),
            )

    def get_today_videos_uploaded(self) -> int:
        """Get number of videos uploaded today."""
        today = datetime.now().strftime("%Y-%m-%d")
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT videos_uploaded FROM daily_stats WHERE date = ?",
                (today,),
            ).fetchone()
            return row["videos_uploaded"] if row else 0

    def can_upload_today(self) -> bool:
        """Check if we can upload more videos today."""
        return self.get_today_videos_uploaded() < settings.max_videos_per_day

    def add_to_queue(
        self,
        title: str,
        script: str = "",
        description: str = "",
        hashtags: str = "",
        tags: str = "",
        priority: int = 0,
    ) -> int:
        """Add content to the processing queue."""
        with self._get_conn() as conn:
            cursor = conn.execute(
                """
                INSERT INTO content_queue (title, script, description, hashtags, tags, priority)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (title, script, description, hashtags, tags, priority),
            )
            return cursor.lastrowid

    def get_next_queue_item(self) -> Optional[dict]:
        """Get next pending item from queue."""
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM content_queue WHERE status = 'pending' ORDER BY priority DESC, created_at ASC LIMIT 1"
            ).fetchone()
            if row:
                conn.execute(
                    "UPDATE content_queue SET status = 'processing', processed_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (row["id"],),
                )
                return dict(row)
            return None

    def log_system(self, level: str, module: str, message: str):
        """Log a system event."""
        with self._get_conn() as conn:
            conn.execute(
                "INSERT INTO system_log (level, module, message) VALUES (?, ?, ?)",
                (level, module, message),
            )

    def get_stats(self) -> dict:
        """Get overall system statistics."""
        with self._get_conn() as conn:
            total_videos = conn.execute("SELECT COUNT(*) FROM videos").fetchone()[0]
            uploaded = conn.execute("SELECT COUNT(*) FROM videos WHERE status = 'uploaded'").fetchone()[0]
            pending = conn.execute("SELECT COUNT(*) FROM videos WHERE status = 'pending'").fetchone()[0]
            errors = conn.execute("SELECT COUNT(*) FROM videos WHERE status = 'error'").fetchone()[0]
            queue_pending = conn.execute("SELECT COUNT(*) FROM content_queue WHERE status = 'pending'").fetchone()[0]

            return {
                "total_videos": total_videos,
                "uploaded": uploaded,
                "pending": pending,
                "errors": errors,
                "queue_pending": queue_pending,
                "today_uploaded": self.get_today_videos_uploaded(),
                "max_per_day": settings.max_videos_per_day,
            }


db = Database()
