"""
Safety and anti-ban utilities for YouTube automation.
"""

import random
import time
from datetime import datetime, timedelta
from loguru import logger

from src.config import settings
from src.core.database import db


class SafetyManager:
    """Manages anti-ban and safety measures."""

    def __init__(self):
        self.daily_uploads = 0
        self.last_upload_time = None

    def can_upload(self) -> bool:
        """Check if it's safe to upload."""
        # Check daily limit
        if not db.can_upload_today():
            logger.warning("Daily upload limit reached")
            return False

        # Check time since last upload
        if self.last_upload_time:
            time_since = (datetime.now() - self.last_upload_time).total_seconds()
            min_interval = settings.min_upload_delay_minutes * 60
            if time_since < min_interval:
                logger.warning(f"Too soon since last upload. Wait {min_interval - time_since:.0f}s more")
                return False

        return True

    def apply_random_delay(self, min_minutes: int = None, max_minutes: int = None):
        """Apply random delay before action."""
        min_m = min_minutes or settings.min_upload_delay_minutes
        max_m = max_minutes or settings.max_upload_delay_minutes

        delay_minutes = random.uniform(min_m, max_m)
        delay_seconds = delay_minutes * 60

        logger.info(f"Applying safety delay: {delay_minutes:.1f} minutes")
        time.sleep(min(delay_seconds, 300))  # Cap at 5 minutes

    def record_upload(self):
        """Record an upload for tracking."""
        self.last_upload_time = datetime.now()
        self.daily_uploads += 1
        db.increment_daily_stat("videos_uploaded")

    def get_safe_upload_window(self) -> tuple[datetime, datetime]:
        """Get recommended upload time window."""
        now = datetime.now()

        # Best times for YouTube (general recommendation)
        # Weekdays: 2-4 PM, Weekends: 9-11 AM
        if now.weekday() < 5:  # Weekday
            safe_start = now.replace(hour=14, minute=0, second=0, microsecond=0)
            safe_end = now.replace(hour=16, minute=0, second=0, microsecond=0)
        else:  # Weekend
            safe_start = now.replace(hour=9, minute=0, second=0, microsecond=0)
            safe_end = now.replace(hour=11, minute=0, second=0, microsecond=0)

        if safe_start < now:
            safe_start += timedelta(days=1)
            safe_end += timedelta(days=1)

        return safe_start, safe_end

    def is_rate_limited(self, api_calls_today: int, limit: int = None) -> bool:
        """Check if approaching API rate limit."""
        max_calls = limit or settings.youtube_api_rate_limit
        return api_calls_today >= max_calls * 0.8  # Warning at 80%

    def get_retry_delay(self, attempt: int, base_delay: float = 5.0) -> float:
        """Calculate exponential backoff delay."""
        delay = base_delay * (2 ** attempt) + random.uniform(0, 1)
        return min(delay, 300)  # Cap at 5 minutes


safety = SafetyManager()


def random_sleep(min_seconds: float = 1.0, max_seconds: float = 5.0):
    """Sleep for a random duration."""
    duration = random.uniform(min_seconds, max_seconds)
    time.sleep(duration)
    return duration


def humanize_delay(action: str = "action"):
    """Add human-like delay before an action."""
    delay = random.uniform(2, 8)
    logger.debug(f"Humanizing {action}: waiting {delay:.1f}s")
    time.sleep(delay)


def check_quota_remaining(api_response_headers: dict) -> dict:
    """Parse API quota from response headers."""
    return {
        "x_quota_remaining": api_response_headers.get("X-Quota-Remaining", "unknown"),
        "x_quota_used": api_response_headers.get("X-Quota-Used", "unknown"),
    }
