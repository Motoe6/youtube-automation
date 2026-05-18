"""
YouTube Uploader - Handles video uploads via YouTube Data API v3 with OAuth2.
"""

import os
import random
import time
from pathlib import Path
from datetime import datetime
from typing import Optional
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import settings
from src.core.database import db


class YouTubeUploader:
    """Uploads videos to YouTube using the Data API v3."""

    YOUTUBE_READ_WRITE_SCOPE = "https://www.googleapis.com/auth/youtube.upload"
    API_SERVICE_NAME = "youtube"
    API_VERSION = "v3"

    def __init__(self):
        self.token_file = Path(settings.youtube_token_file)
        self._service = None

    def get_service(self):
        """Get authenticated YouTube service."""
        if self._service:
            return self._service

        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        creds = None

        # Load existing token
        if self.token_file.exists():
            creds = Credentials.from_authorized_user_file(
                str(self.token_file),
                scopes=[self.YOUTUBE_READ_WRITE_SCOPE],
            )

        # If no valid credentials, run OAuth flow
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                logger.info("Refreshing expired credentials...")
                creds.refresh(Request())
            else:
                logger.info("Starting OAuth2 authentication flow...")
                logger.info("A browser window will open for authentication.")
                logger.info("If running on a server, use 'python -m src.services.youtube_uploader --auth' locally first.")

                client_config = {
                    "installed": {
                        "client_id": settings.youtube_client_id,
                        "client_secret": settings.youtube_client_secret,
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                    }
                }

                flow = InstalledAppFlow.from_client_config(
                    client_config,
                    scopes=[self.YOUTUBE_READ_WRITE_SCOPE],
                )
                creds = flow.run_local_server(port=8080)

            # Save credentials
            self.token_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.token_file, "w") as f:
                f.write(creds.to_json())
            logger.info(f"Credentials saved to {self.token_file}")

        self._service = build(self.API_SERVICE_NAME, self.API_VERSION, credentials=creds)
        return self._service

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=5, min=30, max=120))
    async def upload_video(
        self,
        video_path: str,
        title: str,
        description: str,
        tags: list[str] = None,
        category_id: str = "22",
        thumbnail_path: str = None,
        privacy_status: str = "public",
        scheduled_time: Optional[datetime] = None,
    ) -> dict:
        """Upload a video to YouTube."""
        from googleapiclient.http import MediaFileUpload

        service = self.get_service()

        # Check daily limit
        if not db.can_upload_today():
            raise RuntimeError(f"Daily upload limit reached ({settings.max_videos_per_day})")

        # Anti-ban: random delay
        delay = random.uniform(
            settings.min_upload_delay_minutes * 60,
            settings.max_upload_delay_minutes * 60,
        )
        if not scheduled_time:
            logger.info(f"Anti-ban delay: waiting {delay/60:.1f} minutes before upload...")
            time.sleep(min(delay, 300))  # Cap at 5 min for practical purposes

        # Build request body
        body = {
            "snippet": {
                "title": title,
                "description": description,
                "tags": tags or [],
                "categoryId": category_id,
            },
            "status": {
                "privacyStatus": privacy_status,
                "selfDeclaredMadeForKids": False,
            },
        }

        if scheduled_time:
            body["status"]["privacyStatus"] = "private"
            body["status"]["publishAt"] = scheduled_time.isoformat()

        # Create media upload
        media = MediaFileUpload(
            video_path,
            mimetype="video/*",
            chunksize=-1,
            resumable=True,
        )

        logger.info(f"Uploading video: {title}")
        logger.info(f"File size: {Path(video_path).stat().st_size / (1024*1024):.1f} MB")

        # Execute upload
        request = service.videos().insert(
            part="snippet,status",
            body=body,
            media_body=media,
        )

        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                progress = status.progress() * 100
                logger.info(f"Upload progress: {progress:.1f}%")

        video_id = response.get("id")
        logger.info(f"Video uploaded successfully! ID: {video_id}")
        logger.info(f"URL: https://www.youtube.com/watch?v={video_id}")

        # Upload thumbnail if provided
        if thumbnail_path and Path(thumbnail_path).exists():
            await self._upload_thumbnail(service, video_id, thumbnail_path)

        # Update database
        db.increment_daily_stat("videos_uploaded")

        return {
            "video_id": video_id,
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "title": title,
            "status": response.get("status", {}).get("uploadStatus", "unknown"),
        }

    async def _upload_thumbnail(self, service, video_id: str, thumbnail_path: str):
        """Upload a custom thumbnail."""
        from googleapiclient.http import MediaFileUpload

        try:
            media = MediaFileUpload(thumbnail_path, mimetype="image/jpeg")
            service.thumbnails().set(
                videoId=video_id,
                media_body=media,
            ).execute()
            logger.info(f"Thumbnail uploaded for video {video_id}")
        except Exception as e:
            logger.warning(f"Failed to upload thumbnail: {e}")

    async def schedule_upload(
        self,
        video_path: str,
        title: str,
        description: str,
        scheduled_time: datetime,
        **kwargs,
    ) -> dict:
        """Schedule a video for future upload."""
        # Upload as private first, then set publishAt
        return await self.upload_video(
            video_path=video_path,
            title=title,
            description=description,
            privacy_status="private",
            scheduled_time=scheduled_time,
            **kwargs,
        )

    async def update_video_status(self, video_id: str, privacy_status: str = "public"):
        """Update video privacy status."""
        service = self.get_service()

        service.videos().update(
            part="status",
            body={
                "id": video_id,
                "status": {"privacyStatus": privacy_status},
            },
        ).execute()

        logger.info(f"Video {video_id} status updated to {privacy_status}")


uploader = YouTubeUploader()


def run_auth_flow():
    """Run OAuth2 authentication flow manually."""
    from google_auth_oauthlib.flow import InstalledAppFlow

    client_config = {
        "installed": {
            "client_id": settings.youtube_client_id,
            "client_secret": settings.youtube_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    }

    flow = InstalledAppFlow.from_client_config(
        client_config,
        scopes=[YouTubeUploader.YOUTUBE_READ_WRITE_SCOPE],
    )
    creds = flow.run_local_server(port=8080)

    token_path = Path(settings.youtube_token_file)
    token_path.parent.mkdir(parents=True, exist_ok=True)
    with open(token_path, "w") as f:
        f.write(creds.to_json())

    logger.info(f"Authentication complete! Token saved to {token_path}")


if __name__ == "__main__":
    import sys
    if "--auth" in sys.argv:
        run_auth_flow()
