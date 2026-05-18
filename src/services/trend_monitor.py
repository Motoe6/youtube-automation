"""
Trend Monitor - Fetches and analyzes trending YouTube videos.
"""

import random
from datetime import datetime
from typing import Optional
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import settings
from src.core.database import db


class TrendMonitor:
    """Monitors YouTube trending videos and extracts patterns."""

    def __init__(self):
        self.api_key = settings.youtube_api_key
        self.regions = settings.trend_regions if isinstance(settings.trend_regions, list) else ["MX", "US"]
        self.categories = settings.trend_categories if isinstance(settings.trend_categories, list) else ["22"]
        self.base_url = "https://www.googleapis.com/youtube/v3"

    def _get_headers(self) -> dict:
        return {"Accept": "application/json"}

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=4, max=30))
    def fetch_trending_videos(
        self,
        region: str = "MX",
        category: str = "22",
        max_results: int = 20,
    ) -> list[dict]:
        """Fetch trending videos for a region and category."""
        import httpx

        url = f"{self.base_url}/videos"
        params = {
            "part": "snippet,statistics,contentDetails",
            "chart": "mostPopular",
            "regionCode": region,
            "videoCategoryId": category,
            "maxResults": min(max_results, 50),
            "key": self.api_key,
        }

        logger.info(f"Fetching trending videos for region={region}, category={category}")

        with httpx.Client(timeout=30) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

        videos = []
        for item in data.get("items", []):
            snippet = item.get("snippet", {})
            stats = item.get("statistics", {})
            content = item.get("contentDetails", {})

            video = {
                "video_id": item.get("id"),
                "title": snippet.get("title", ""),
                "channel": snippet.get("channelTitle", ""),
                "channel_id": snippet.get("channelId", ""),
                "description": snippet.get("description", "")[:200],
                "thumbnail": snippet.get("thumbnails", {}).get("high", {}).get("url", ""),
                "published_at": snippet.get("publishedAt", ""),
                "views": int(stats.get("viewCount", 0)),
                "likes": int(stats.get("likeCount", 0)),
                "comments": int(stats.get("commentCount", 0)),
                "duration": content.get("duration", ""),
                "category": category,
                "region": region,
                "tags": snippet.get("tags", []),
                "analyzed_at": datetime.now().isoformat(),
            }
            videos.append(video)

            # Save to database
            db.add_trend(video)

        logger.info(f"Fetched {len(videos)} trending videos from {region}")
        return videos

    def fetch_all_trends(self, max_results: int = 20) -> list[dict]:
        """Fetch trends from all configured regions and categories."""
        all_videos = []

        for region in self.regions:
            for category in self.categories:
                try:
                    # Add random delay to avoid rate limiting
                    delay = random.uniform(1, 3)
                    logger.debug(f"Waiting {delay:.1f}s before next API call")

                    videos = self.fetch_trending_videos(region, category, max_results)
                    all_videos.extend(videos)
                except Exception as e:
                    logger.error(f"Error fetching trends for {region}/{category}: {e}")
                    continue

        logger.info(f"Total trending videos collected: {len(all_videos)}")
        return all_videos

    def extract_keywords(self, videos: list[dict]) -> dict:
        """Extract common keywords and patterns from trending videos."""
        from collections import Counter

        all_titles = [v["title"] for v in videos]
        all_tags = []
        for v in videos:
            all_tags.extend(v.get("tags", []))

        # Simple keyword extraction from titles
        stop_words = {
            "el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del",
            "en", "con", "por", "para", "que", "se", "es", "son", "como", "mas",
            "the", "and", "for", "are", "but", "not", "you", "all", "can", "had",
            "her", "was", "one", "our", "out", "this", "have", "from", "they",
        }

        word_freq = Counter()
        for title in all_titles:
            words = title.lower().split()
            for word in words:
                word = word.strip(".,!?;:\"'()[]{}")
                if len(word) > 3 and word not in stop_words:
                    word_freq[word] += 1

        # Most common tags
        tag_freq = Counter(all_tags)

        return {
            "top_title_words": dict(word_freq.most_common(30)),
            "top_tags": dict(tag_freq.most_common(30)),
            "avg_views": sum(v["views"] for v in videos) / len(videos) if videos else 0,
            "avg_duration": self._avg_duration(videos),
            "total_videos_analyzed": len(videos),
        }

    def _avg_duration(self, videos: list[dict]) -> float:
        """Calculate average duration in seconds."""
        durations = []
        for v in videos:
            dur = v.get("duration", "")
            if dur:
                try:
                    # Parse ISO 8601 duration (PT1H2M3S)
                    import re
                    hours = int(re.search(r"(\d+)H", dur).group(1)) if re.search(r"(\d+)H", dur) else 0
                    minutes = int(re.search(r"(\d+)M", dur).group(1)) if re.search(r"(\d+)M", dur) else 0
                    seconds = int(re.search(r"(\d+)S", dur).group(1)) if re.search(r"(\d+)S", dur) else 0
                    durations.append(hours * 3600 + minutes * 60 + seconds)
                except (AttributeError, ValueError):
                    pass

        return sum(durations) / len(durations) if durations else 0

    def get_trending_topics(self, hours: int = 24) -> list[dict]:
        """Get trending topics from recently analyzed videos."""
        trends = db.get_recent_trends(hours=hours)
        if not trends:
            # Fetch fresh trends
            trends = self.fetch_all_trends()

        # Group by topic similarity (simple: by common words)
        topic_groups = {}
        for trend in trends:
            title = trend.get("title", "").lower()
            # Use first significant word as topic key
            words = [w for w in title.split() if len(w) > 4]
            if words:
                topic_key = words[0]
                if topic_key not in topic_groups:
                    topic_groups[topic_key] = []
                topic_groups[topic_key].append(trend)

        # Sort by total views
        sorted_topics = sorted(
            topic_groups.items(),
            key=lambda x: sum(v.get("views", 0) for v in x[1]),
            reverse=True,
        )

        return [
            {
                "topic": topic,
                "video_count": len(videos),
                "total_views": sum(v.get("views", 0) for v in videos),
                "videos": videos[:5],
            }
            for topic, videos in sorted_topics[:10]
        ]


trend_monitor = TrendMonitor()
