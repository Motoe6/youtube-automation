"""
General utility functions.
"""

import re
import hashlib
from pathlib import Path
from typing import Optional
from loguru import logger


def sanitize_filename(filename: str, max_length: int = 100) -> str:
    """Sanitize a string for use as a filename."""
    # Remove or replace invalid characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Remove leading/trailing whitespace and periods
    sanitized = sanitized.strip('. ')
    # Truncate to max length
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length]
    return sanitized


def generate_unique_id(prefix: str = "vid") -> str:
    """Generate a unique ID."""
    import uuid
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def calculate_content_hash(content: str) -> str:
    """Calculate hash of content for deduplication."""
    return hashlib.sha256(content.encode()).hexdigest()[:16]


def estimate_reading_time(text: str, words_per_minute: int = 150) -> float:
    """Estimate reading/speaking time in minutes."""
    word_count = len(text.split())
    return word_count / words_per_minute


def estimate_video_duration(script: str, words_per_minute: int = 150) -> int:
    """Estimate video duration in seconds."""
    minutes = estimate_reading_time(script, words_per_minute)
    return int(minutes * 60)


def format_duration(seconds: int) -> str:
    """Format seconds to HH:MM:SS."""
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to max length."""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def extract_keywords(text: str, min_length: int = 4) -> list[str]:
    """Extract potential keywords from text."""
    stop_words = {
        "the", "and", "for", "are", "but", "not", "you", "all", "can", "had",
        "her", "was", "one", "our", "out", "this", "have", "from", "they",
        "el", "la", "los", "las", "un", "una", "de", "del", "en", "con",
        "por", "para", "que", "se", "es", "son", "como", "mas", "su", "le",
        "lo", "mas", "muy", "sus", "sin", "sobre", "entre", "hasta",
    }

    words = re.findall(r'\b\w+\b', text.lower())
    return [w for w in words if len(w) >= min_length and w not in stop_words]


def get_file_size_human(path: Path) -> str:
    """Get human-readable file size."""
    size = path.stat().st_size
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def clean_temp_files(directory: str = "data/temp", max_age_days: int = 1):
    """Clean temporary files older than max_age_days."""
    import time
    from pathlib import Path

    temp_dir = Path(directory)
    if not temp_dir.exists():
        return

    cutoff = time.time() - (max_age_days * 86400)
    cleaned = 0

    for f in temp_dir.iterdir():
        if f.is_file() and f.stat().st_mtime < cutoff:
            f.unlink()
            cleaned += 1

    logger.info(f"Cleaned {cleaned} temp files")


def validate_video_file(path: str) -> bool:
    """Validate that a video file exists and is valid."""
    video_path = Path(path)
    if not video_path.exists():
        return False

    # Check file size (should be at least 1MB)
    if video_path.stat().st_size < 1_000_000:
        return False

    # Check extension
    valid_extensions = {'.mp4', '.mov', '.avi', '.mkv'}
    if video_path.suffix.lower() not in valid_extensions:
        return False

    return True


def validate_image_file(path: str) -> bool:
    """Validate that an image file exists and is valid."""
    img_path = Path(path)
    if not img_path.exists():
        return False

    valid_extensions = {'.jpg', '.jpeg', '.png', '.webp'}
    return img_path.suffix.lower() in valid_extensions
