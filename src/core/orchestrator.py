"""
Main Orchestrator - Coordinates the entire content creation pipeline.
"""

import asyncio
import random
import time
from datetime import datetime
from loguru import logger

from src.config import settings
from src.core.database import db
from src.services.trend_monitor import trend_monitor
from src.agents.content_generator import content_generator
from src.services.video_creator import video_creator
from src.services.youtube_uploader import uploader
from src.services.notification import notifier


class Orchestrator:
    """Main orchestrator that coordinates the full content pipeline."""

    def __init__(self):
        self.is_running = False

    async def run_full_pipeline(self, topic: str = None) -> dict:
        """Run the complete content creation and upload pipeline."""
        start_time = time.time()
        result = {"success": False, "steps": {}}

        try:
            # Check daily limit
            if not db.can_upload_today():
                msg = f"Daily upload limit reached ({settings.max_videos_per_day})"
                logger.warning(msg)
                result["error"] = msg
                return result

            logger.info("=" * 60)
            logger.info("STARTING FULL CONTENT PIPELINE")
            logger.info("=" * 60)

            # Step 1: Analyze trends (if no topic provided)
            if not topic:
                logger.info("Step 1: Analyzing trends to find topic...")
                trends = trend_monitor.fetch_all_trends()
                analysis = trend_monitor.extract_keywords(trends)
                trending_topics = trend_monitor.get_trending_topics()

                if trending_topics:
                    topic = trending_topics[0]["topic"]
                    logger.info(f"Selected trending topic: {topic}")
                else:
                    topic = self._get_default_topic()

                result["steps"]["trend_analysis"] = {
                    "trends_found": len(trends),
                    "selected_topic": topic,
                }

            # Step 2: Generate content
            logger.info(f"Step 2: Generating content for: {topic}")
            content = content_generator.generate_full_content(topic)
            result["steps"]["content_generation"] = {
                "title": content["title"],
                "script_length": len(content.get("full_script", "")),
            }

            # Step 3: Create video
            logger.info("Step 3: Creating video...")
            video_result = await video_creator.create_video(content)
            result["steps"]["video_creation"] = {
                "video_path": video_result["video_path"],
                "thumbnail_path": video_result["thumbnail_path"],
            }

            # Step 4: Upload to YouTube
            logger.info("Step 4: Uploading to YouTube...")
            upload_result = await uploader.upload_video(
                video_path=video_result["video_path"],
                title=content["title"],
                description=content["description"],
                tags=content.get("tags", []),
                category_id=str(content.get("category_id", "22")),
                thumbnail_path=video_result["thumbnail_path"],
            )
            result["steps"]["upload"] = upload_result

            # Step 5: Update database
            video_db_id = db.add_video(
                title=content["title"],
                description=content["description"],
                niche=content["niche"],
                video_type=content["video_type"],
                file_path=video_result["video_path"],
                thumbnail_path=video_result["thumbnail_path"],
            )
            db.update_video_youtube_id(video_db_id, upload_result["video_id"])

            # Step 6: Send notification
            await notifier.video_uploaded({
                **upload_result,
                "niche": content["niche"],
                "daily_count": db.get_today_videos_uploaded(),
            })

            result["success"] = True
            result["total_time"] = time.time() - start_time

            logger.info("=" * 60)
            logger.info(f"PIPELINE COMPLETE in {result['total_time']:.1f}s")
            logger.info(f"Video URL: {upload_result['url']}")
            logger.info("=" * 60)

        except Exception as e:
            logger.error(f"Pipeline failed: {e}", exc_info=True)
            result["error"] = str(e)
            db.increment_daily_stat("errors")

            await notifier.video_error(str(e), f"Topic: {topic}")

        return result

    async def run_manual_pipeline(self, topic: str, title: str = None, custom_script: str = None) -> dict:
        """Run pipeline with manual inputs for testing."""
        logger.info("Running MANUAL pipeline...")

        result = {"success": False, "steps": {}}

        try:
            # Generate content with manual topic
            content = content_generator.generate_full_content(topic)

            # Override if custom values provided
            if title:
                content["title"] = title
            if custom_script:
                content["full_script"] = custom_script
                content["script"]["full_script"] = custom_script

            # Create video
            video_result = await video_creator.create_video(content)
            result["steps"]["video_creation"] = video_result

            # Upload
            upload_result = await uploader.upload_video(
                video_path=video_result["video_path"],
                title=content["title"],
                description=content["description"],
                tags=content.get("tags", []),
                category_id=str(content.get("category_id", "22")),
                thumbnail_path=video_result["thumbnail_path"],
            )
            result["steps"]["upload"] = upload_result
            result["success"] = True

        except Exception as e:
            logger.error(f"Manual pipeline failed: {e}", exc_info=True)
            result["error"] = str(e)

        return result

    async def generate_only(self, topic: str) -> dict:
        """Generate content without uploading (for review)."""
        logger.info(f"Generating content only for: {topic}")

        content = content_generator.generate_full_content(topic)
        video_result = await video_creator.create_video(content)

        # Save to database as pending
        db.add_video(
            title=content["title"],
            description=content["description"],
            niche=content["niche"],
            video_type=content["video_type"],
            file_path=video_result["video_path"],
            thumbnail_path=video_result["thumbnail_path"],
        )

        return {
            "content": content,
            "video": video_result,
        }

    def _get_default_topic(self) -> str:
        """Get a default topic based on niche."""
        default_topics = {
            "facts": "datos curiosos que nadie te ha contado",
            "curiosidades": "cosas extranas que pasan en el mundo",
            "motivacion": "habitos que cambiaran tu vida",
            "top10": "las 10 cosas mas increibles del mundo",
            "ciencia": "descubrimientos cientificos recientes",
            "historia": "eventos historicos que cambiaron el mundo",
            "tecnologia": "tecnologias que existiran en 2030",
            "misterio": "misterios sin resolver mas fascinantes",
        }
        return default_topics.get(settings.niche, "datos increibles")

    async def run_scheduled_cycle(self):
        """Run a single scheduled cycle of content creation."""
        logger.info("Starting scheduled content cycle...")

        # Check if we can upload today
        if not db.can_upload_today():
            logger.info("Daily limit reached, skipping cycle")
            return

        # Run full pipeline
        result = await self.run_full_pipeline()

        if result["success"]:
            logger.info("Scheduled cycle completed successfully")
        else:
            logger.error(f"Scheduled cycle failed: {result.get('error')}")

        # Log stats
        stats = db.get_stats()
        await notifier.system_status(stats)


orchestrator = Orchestrator()
