"""
Scheduler - Manages automated content creation cycles.
"""

import asyncio
from datetime import datetime
from loguru import logger
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger

from src.config import settings
from src.core.database import db
from src.core.orchestrator import orchestrator
from src.services.notification import notifier
from src.services.trend_monitor import trend_monitor


class Scheduler:
    """Manages scheduled content creation tasks."""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self._setup_jobs()

    def _setup_jobs(self):
        """Configure all scheduled jobs."""

        # Main content creation job
        if settings.schedule_interval_hours > 0:
            self.scheduler.add_job(
                self._run_content_cycle,
                IntervalTrigger(hours=settings.schedule_interval_hours),
                id="content_cycle",
                name="Content Creation Cycle",
                replace_existing=True,
            )
            logger.info(f"Content cycle scheduled every {settings.schedule_interval_hours} hours")

        # Trend monitoring job (more frequent)
        self.scheduler.add_job(
            self._monitor_trends,
            IntervalTrigger(hours=6),
            id="trend_monitor",
            name="Trend Monitoring",
            replace_existing=True,
        )

        # Daily status report
        self.scheduler.add_job(
            self._daily_report,
            CronTrigger(hour=20, minute=0),  # 8 PM daily
            id="daily_report",
            name="Daily Status Report",
            replace_existing=True,
        )

        # Database cleanup (weekly)
        self.scheduler.add_job(
            self._cleanup_old_data,
            CronTrigger(day_of_week="sun", hour=3, minute=0),
            id="db_cleanup",
            name="Database Cleanup",
            replace_existing=True,
        )

    async def _run_content_cycle(self):
        """Run a content creation cycle."""
        logger.info("=" * 50)
        logger.info("SCHEDULED CONTENT CYCLE STARTING")
        logger.info("=" * 50)

        try:
            result = await orchestrator.run_full_pipeline()
            if result["success"]:
                logger.info("Content cycle completed successfully")
            else:
                logger.error(f"Content cycle failed: {result.get('error')}")
        except Exception as e:
            logger.error(f"Content cycle error: {e}", exc_info=True)
            await notifier.video_error(str(e), "Scheduled content cycle")

    async def _monitor_trends(self):
        """Monitor and analyze trends."""
        logger.info("Running trend monitoring...")

        try:
            trends = trend_monitor.fetch_all_trends()
            analysis = trend_monitor.extract_keywords(trends)

            logger.info(f"Analyzed {len(trends)} trending videos")
            logger.info(f"Top keywords: {list(analysis.get('top_title_words', {}).keys())[:10]}")

        except Exception as e:
            logger.error(f"Trend monitoring error: {e}")

    async def _daily_report(self):
        """Send daily status report."""
        stats = db.get_stats()
        await notifier.system_status(stats)
        logger.info(f"Daily report sent: {stats}")

    async def _cleanup_old_data(self):
        """Clean up old temporary files and data."""
        import shutil
        from pathlib import Path

        # Clean temp directory
        temp_dir = Path("data/temp")
        if temp_dir.exists():
            for f in temp_dir.iterdir():
                try:
                    if f.is_file():
                        f.unlink()
                except Exception as e:
                    logger.warning(f"Failed to delete {f}: {e}")

        # Clean old audio files (keep last 7 days)
        audio_dir = Path("data/audio")
        if audio_dir.exists():
            cutoff = datetime.now()
            for f in audio_dir.iterdir():
                if f.is_file():
                    age = (cutoff - datetime.fromtimestamp(f.stat().st_mtime)).days
                    if age > 7:
                        f.unlink()
                        logger.info(f"Deleted old audio: {f}")

        logger.info("Cleanup completed")

    def start(self):
        """Start the scheduler."""
        self.scheduler.start()
        logger.info("Scheduler started")

    def stop(self):
        """Stop the scheduler."""
        self.scheduler.shutdown()
        logger.info("Scheduler stopped")

    def get_jobs(self) -> list:
        """Get all scheduled jobs."""
        return [
            {
                "id": job.id,
                "name": job.name,
                "next_run": str(job.next_run_time) if job.next_run_time else "N/A",
            }
            for job in self.scheduler.get_jobs()
        ]


scheduler = Scheduler()
