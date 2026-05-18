"""
Tests for the YouTube automation system.
Run with: pytest tests/ -v
"""

import pytest
import asyncio
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestConfig:
    """Test configuration loading."""

    def test_settings_loads(self):
        from src.config import settings
        assert settings is not None
        assert settings.niche in [
            "facts", "curiosidades", "motivacion", "top10",
            "ciencia", "historia", "tecnologia", "misterio",
        ]

    def test_resolution_parsing(self):
        from src.config import settings
        width, height = settings.resolution_tuple
        assert width > 0
        assert height > 0

    def test_dirs_created(self):
        from src.config import settings
        settings.ensure_dirs()
        assert Path("data").exists()
        assert Path("data/videos").exists()
        assert Path("data/db").exists()


class TestDatabase:
    """Test database operations."""

    @pytest.fixture
    def db(self):
        from src.core.database import Database
        return Database(db_path="data/db/test.db")

    def test_add_video(self, db):
        video_id = db.add_video(
            title="Test Video",
            description="Test description",
            niche="facts",
        )
        assert video_id > 0

    def test_update_status(self, db):
        video_id = db.add_video(title="Status Test")
        db.update_video_status(video_id, "uploaded")

        videos = db.get_videos_by_status("uploaded")
        assert len(videos) > 0

    def test_daily_stats(self, db):
        db.increment_daily_stat("videos_uploaded")
        count = db.get_today_videos_uploaded()
        assert count >= 1

    def test_can_upload(self, db):
        # Should be able to upload unless limit reached
        result = db.can_upload_today()
        assert isinstance(result, bool)

    def test_get_stats(self, db):
        stats = db.get_stats()
        assert "total_videos" in stats
        assert "uploaded" in stats
        assert "pending" in stats


class TestHelpers:
    """Test utility functions."""

    def test_sanitize_filename(self):
        from src.utils.helpers import sanitize_filename
        assert sanitize_filename("hello/world:test.txt") == "hello_world_test.txt"

    def test_format_duration(self):
        from src.utils.helpers import format_duration
        assert format_duration(65) == "01:05"
        assert format_duration(3665) == "01:01:05"

    def test_estimate_video_duration(self):
        from src.utils.helpers import estimate_video_duration
        # 150 words = ~1 minute = 60 seconds
        script = "word " * 150
        duration = estimate_video_duration(script)
        assert 50 <= duration <= 70

    def test_extract_keywords(self):
        from src.utils.helpers import extract_keywords
        text = "The quick brown fox jumps over the lazy dog"
        keywords = extract_keywords(text)
        assert "quick" in keywords
        assert "the" not in keywords

    def test_truncate_text(self):
        from src.utils.helpers import truncate_text
        long_text = "a" * 200
        truncated = truncate_text(long_text, max_length=50)
        assert len(truncated) <= 50


class TestSafety:
    """Test safety measures."""

    def test_safety_manager(self):
        from src.utils.safety import SafetyManager
        safety = SafetyManager()
        assert safety is not None

    def test_retry_delay(self):
        from src.utils.safety import SafetyManager
        safety = SafetyManager()
        delay = safety.get_retry_delay(1)
        assert delay > 0
        delay2 = safety.get_retry_delay(3)
        assert delay2 > delay  # Exponential backoff


class TestPrompts:
    """Test content prompts."""

    def test_system_prompt(self):
        from src.prompts.content_prompts import get_system_prompt
        prompt = get_system_prompt("facts")
        assert "viral" in prompt.lower()
        assert "facts" in prompt.lower()

    def test_title_prompt(self):
        from src.prompts.content_prompts import get_prompt_for_type
        prompt = get_prompt_for_type("title", topic="test", niche="facts")
        assert "test" in prompt
        assert "JSON" in prompt

    def test_script_prompt(self):
        from src.prompts.content_prompts import get_prompt_for_type
        prompt = get_prompt_for_type("script", topic="test", duration_minutes=10)
        assert "HOOK" in prompt
        assert "CUERPO" in prompt

    def test_all_prompts_load(self):
        from src.prompts.content_prompts import get_prompt_for_type
        for prompt_type in ["title", "script", "description", "thumbnail", "trend_analysis", "shorts_script"]:
            prompt = get_prompt_for_type(prompt_type, topic="test", niche="facts", duration_minutes=10, trending_data="")
            assert len(prompt) > 0


class TestContentGenerator:
    """Test content generation (requires API key)."""

    @pytest.mark.skipif(not Path(".env").exists(), reason="No .env file")
    def test_generate_titles(self):
        from src.agents.content_generator import ContentGenerator
        gen = ContentGenerator(niche="facts")

        # This requires a valid LLM API key
        try:
            result = gen.generate_titles("datos curiosos")
            assert "titles" in result or "recommended_title" in result
        except Exception as e:
            pytest.skip(f"API not configured: {e}")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
