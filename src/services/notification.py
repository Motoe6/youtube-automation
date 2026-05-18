"""
Notification Service - Telegram notifications for system events.
"""

import httpx
from loguru import logger

from src.config import settings


class NotificationService:
    """Sends notifications via Telegram."""

    def __init__(self):
        self.bot_token = settings.telegram_bot_token
        self.chat_id = settings.telegram_chat_id
        self.enabled = bool(self.bot_token and self.chat_id)

    async def send(self, message: str, parse_mode: str = "HTML"):
        """Send a notification message."""
        if not self.enabled:
            logger.debug("Notifications disabled (no Telegram config)")
            return

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(
                    url,
                    json={
                        "chat_id": self.chat_id,
                        "text": message,
                        "parse_mode": parse_mode,
                        "disable_web_page_preview": True,
                    },
                )
                response.raise_for_status()
                logger.info("Notification sent successfully")
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")

    async def video_uploaded(self, video_data: dict):
        """Send notification when video is uploaded."""
        message = f"""
<b>Video Uploaded Successfully!</b>

<b>Title:</b> {video_data.get('title', 'N/A')}
<b>Video ID:</b> {video_data.get('video_id', 'N/A')}
<b>URL:</b> {video_data.get('url', 'N/A')}
<b>Niche:</b> {video_data.get('niche', 'N/A')}

<b>Daily Progress:</b> {video_data.get('daily_count', 0)}/{settings.max_videos_per_day}
        """.strip()

        await self.send(message)

    async def video_error(self, error: str, context: str = ""):
        """Send notification when error occurs."""
        message = f"""
<b>Error in Video Pipeline</b>

<b>Error:</b> {error}
<b>Context:</b> {context}
        """.strip()

        await self.send(message)

    async def system_status(self, stats: dict):
        """Send system status report."""
        message = f"""
<b>System Status Report</b>

Total Videos: {stats.get('total_videos', 0)}
Uploaded: {stats.get('uploaded', 0)}
Pending: {stats.get('pending', 0)}
Errors: {stats.get('errors', 0)}
Queue: {stats.get('queue_pending', 0)}

Today: {stats.get('today_uploaded', 0)}/{stats.get('max_per_day', 3)}
        """.strip()

        await self.send(message)

    async def trend_alert(self, topics: list[dict]):
        """Send alert about trending topics."""
        topic_list = "\n".join([
            f"  - {t['topic']} ({t['video_count']} videos, {t['total_views']:,} views)"
            for t in topics[:5]
        ])

        message = f"""
<b>Trending Topics Alert</b>

{topic_list}
        """.strip()

        await self.send(message)


notifier = NotificationService()
