"""
Configuration manager - loads and validates all settings from .env
"""

import os
from pathlib import Path
from typing import Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # YouTube API
    youtube_api_key: str = ""
    youtube_client_id: str = ""
    youtube_client_secret: str = ""
    youtube_channel_id: str = ""
    youtube_token_file: str = "data/credentials/youtube_token.json"

    # LLM
    llm_provider: str = "openai"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-20250514"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    openrouter_api_key: str = ""
    openrouter_model: str = "anthropic/claude-sonnet-4-20250514"

    # TTS
    elevenlabs_api_key: str = ""
    elevenlabs_voice_id: str = "EXAVITQu4vr4xnSDxMaL"
    tts_fallback: str = "edge-tts"
    tts_language: str = "es-MX"

    # Image generation
    image_provider: str = "none"
    stability_api_key: str = ""
    replicate_api_token: str = ""

    # Telegram
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    # Scheduler
    schedule_interval_hours: int = 24
    max_videos_per_day: int = 3

    # Content
    niche: str = "facts"
    video_type: str = "long"
    trend_regions: str = "MX,US"
    trend_categories: str = "22,27,28"

    # Video
    video_resolution: str = "1080p"
    video_fps: int = 30
    background_music_volume: float = 0.15
    subtitle_style: str = "bold_yellow"
    transition_duration: float = 0.5

    # Anti-ban
    min_upload_delay_minutes: int = 30
    max_upload_delay_minutes: int = 120
    youtube_api_rate_limit: int = 100

    # Logging
    log_level: str = "INFO"
    log_file: str = "data/logs/automation.log"

    # Database
    db_path: str = "data/db/youtube_automation.db"

    # Runtime mode
    manual_mode: bool = False

    @field_validator("trend_regions", mode="before")
    @classmethod
    def parse_regions(cls, v):
        if isinstance(v, str):
            return [r.strip() for r in v.split(",")]
        return v

    @field_validator("trend_categories", mode="before")
    @classmethod
    def parse_categories(cls, v):
        if isinstance(v, str):
            return [c.strip() for c in v.split(",")]
        return v

    @property
    def resolution_tuple(self) -> tuple[int, int]:
        res_map = {
            "1080p": (1920, 1080),
            "720p": (1280, 720),
            "480p": (854, 480),
            "shorts": (1080, 1920),
        }
        return res_map.get(self.video_resolution, (1920, 1080))

    @property
    def is_shorts(self) -> bool:
        return self.video_type == "short" or self.video_resolution == "shorts"

    def ensure_dirs(self):
        """Create all required directories."""
        dirs = [
            DATA_DIR,
            DATA_DIR / "videos",
            DATA_DIR / "audio",
            DATA_DIR / "images",
            DATA_DIR / "thumbnails",
            DATA_DIR / "logs",
            DATA_DIR / "db",
            DATA_DIR / "credentials",
            DATA_DIR / "temp",
        ]
        for d in dirs:
            d.mkdir(parents=True, exist_ok=True)

    def validate_critical(self) -> list[str]:
        """Return list of missing critical configuration."""
        missing = []
        if not self.youtube_api_key:
            missing.append("YOUTUBE_API_KEY")
        if not self.llm_provider:
            missing.append("LLM_PROVIDER")

        if self.llm_provider == "openai" and not self.openai_api_key:
            missing.append("OPENAI_API_KEY")
        elif self.llm_provider == "anthropic" and not self.anthropic_api_key:
            missing.append("ANTHROPIC_API_KEY")
        elif self.llm_provider == "groq" and not self.groq_api_key:
            missing.append("GROQ_API_KEY")
        elif self.llm_provider == "openrouter" and not self.openrouter_api_key:
            missing.append("OPENROUTER_API_KEY")

        if not self.elevenlabs_api_key:
            missing.append("ELEVENLABS_API_KEY (using fallback TTS)")

        return missing


settings = Settings()
settings.ensure_dirs()
