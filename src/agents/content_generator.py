"""
Content Generator Agent - Creates titles, scripts, descriptions, and metadata.
"""

import json
from datetime import datetime
from loguru import logger

from src.services.llm_service import llm
from src.prompts.content_prompts import (
    get_system_prompt,
    get_prompt_for_type,
    NICHE_DESCRIPTIONS,
)
from src.config import settings


class ContentGenerator:
    """Generates all content assets for a YouTube video."""

    def __init__(self, niche: str = None):
        self.niche = niche or settings.niche
        self.system_prompt = get_system_prompt(self.niche)

    def generate_titles(self, topic: str, count: int = 10) -> dict:
        """Generate viral title options."""
        logger.info(f"Generating titles for topic: {topic}")

        prompt = get_prompt_for_type("title", topic=topic, niche=self.niche)

        result = llm.generate_json(
            system_prompt=self.system_prompt,
            user_prompt=prompt,
            temperature=0.9,
        )

        logger.info(f"Generated {len(result.get('titles', []))} title options")
        return result

    def generate_script(self, topic: str, title: str = "") -> dict:
        """Generate full video script."""
        logger.info(f"Generating script for: {topic}")

        if settings.is_shorts:
            prompt = get_prompt_for_type("shorts_script", topic=topic)
            duration_minutes = 1
        else:
            prompt = get_prompt_for_type(
                "script", topic=topic, duration_minutes=10
            )
            duration_minutes = 10

        result = llm.generate_json(
            system_prompt=self.system_prompt,
            user_prompt=prompt,
            temperature=0.85,
            max_tokens=8192,
        )

        logger.info(f"Script generated, estimated duration: {result.get('estimated_duration_seconds', 0)}s")
        return result

    def generate_description(self, title: str, script: str = "") -> dict:
        """Generate SEO-optimized description."""
        logger.info(f"Generating description for: {title}")

        prompt = get_prompt_for_type("description", title=title)

        result = llm.generate_json(
            system_prompt=self.system_prompt,
            user_prompt=prompt,
            temperature=0.7,
        )

        return result

    def generate_thumbnail_concept(self, title: str) -> dict:
        """Generate thumbnail concept and image prompt."""
        logger.info(f"Generating thumbnail concept for: {title}")

        prompt = get_prompt_for_type("thumbnail", title=title)

        result = llm.generate_json(
            system_prompt=self.system_prompt,
            user_prompt=prompt,
            temperature=0.9,
        )

        return result

    def analyze_trends(self, trending_data: list[dict]) -> dict:
        """Analyze trending videos and find patterns."""
        logger.info(f"Analyzing {len(trending_data)} trending videos")

        # Format trending data for the prompt
        data_str = "\n".join([
            f"- \"{v.get('title', '')}\" | {v.get('channel', '')} | {v.get('views', 0):,} views | Cat: {v.get('category', '')}"
            for v in trending_data[:20]
        ])

        prompt = get_prompt_for_type("trend_analysis", trending_data=data_str)

        result = llm.generate_json(
            system_prompt=self.system_prompt,
            user_prompt=prompt,
            temperature=0.7,
        )

        return result

    def generate_full_content(self, topic: str) -> dict:
        """Generate complete content package in one flow."""
        logger.info(f"Generating full content package for: {topic}")

        # Step 1: Generate titles
        titles_result = self.generate_titles(topic)
        recommended_title = titles_result.get("recommended_title", titles_result.get("titles", [{}])[0].get("title", topic))

        # Step 2: Generate script
        script_result = self.generate_script(topic, recommended_title)
        full_script = script_result.get("full_script", "")

        # Step 3: Generate description
        desc_result = self.generate_description(recommended_title, full_script)
        description = desc_result.get("description", "")
        hashtags = desc_result.get("hashtags", [])
        tags = desc_result.get("tags", [])
        category_id = desc_result.get("category_id", 22)

        # Step 4: Generate thumbnail concept
        thumbnail_result = self.generate_thumbnail_concept(recommended_title)

        content = {
            "topic": topic,
            "title": recommended_title,
            "title_options": titles_result.get("titles", []),
            "script": script_result,
            "full_script": full_script,
            "description": description,
            "hashtags": hashtags,
            "tags": tags,
            "category_id": category_id,
            "thumbnail_concept": thumbnail_result,
            "niche": self.niche,
            "video_type": "short" if settings.is_shorts else "long",
            "generated_at": datetime.now().isoformat(),
        }

        logger.info(f"Full content package generated successfully")
        return content


content_generator = ContentGenerator()
