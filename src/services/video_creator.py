"""
Video Creator - Generates complete videos from scripts with TTS, visuals, subtitles, and music.
"""

import asyncio
import random
from pathlib import Path
from datetime import datetime
from loguru import logger

from src.config import settings
from src.services.tts_service import tts_service


class VideoCreator:
    """Creates complete YouTube videos from content packages."""

    def __init__(self):
        self.output_dir = Path("data/videos")
        self.image_dir = Path("data/images")
        self.audio_dir = Path("data/audio")
        self.thumb_dir = Path("data/thumbnails")
        self.temp_dir = Path("data/temp")

        for d in [self.output_dir, self.image_dir, self.audio_dir, self.thumb_dir, self.temp_dir]:
            d.mkdir(parents=True, exist_ok=True)

        self.width, self.height = settings.resolution_tuple

    async def create_video(self, content: dict) -> dict:
        """Create a complete video from a content package."""
        logger.info("Starting video creation process...")

        video_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        script = content.get("full_script", content.get("script", {}).get("full_script", ""))
        title = content.get("title", "video")

        # Step 1: Generate narration audio
        logger.info("Step 1: Generating narration audio...")
        audio_path = await tts_service.generate_audio(
            script,
            output_filename=f"narration_{video_id}.mp3",
        )

        # Step 2: Generate background images/visuals
        logger.info("Step 2: Generating visuals...")
        image_paths = await self._generate_visuals(content, video_id)

        # Step 3: Generate thumbnail
        logger.info("Step 3: Generating thumbnail...")
        thumbnail_path = await self._generate_thumbnail(content, video_id)

        # Step 4: Build final video with FFmpeg
        logger.info("Step 4: Building final video...")
        final_video_path = await self._build_video(
            audio_path=audio_path,
            image_paths=image_paths,
            title=title,
            video_id=video_id,
        )

        # Step 5: Add subtitles (burned in)
        logger.info("Step 5: Adding subtitles...")
        final_with_subs = await self._add_subtitles(
            video_path=final_video_path,
            script=script,
            video_id=video_id,
        )

        result = {
            "video_path": str(final_with_subs or final_video_path),
            "thumbnail_path": str(thumbnail_path),
            "audio_path": str(audio_path),
            "title": title,
            "video_id": video_id,
        }

        logger.info(f"Video creation complete: {result['video_path']}")
        return result

    async def _generate_visuals(self, content: dict, video_id: str) -> list[Path]:
        """Generate or select background visuals."""
        image_paths = []

        # Try to generate images with AI if provider is configured
        if settings.image_provider != "none":
            try:
                image_paths = await self._generate_ai_images(content, video_id)
            except Exception as e:
                logger.warning(f"AI image generation failed: {e}, using fallback")

        # Fallback: use solid color backgrounds with text
        if not image_paths:
            image_paths = await self._generate_fallback_visuals(content, video_id)

        return image_paths

    async def _generate_ai_images(self, content: dict, video_id: str) -> list[Path]:
        """Generate images using AI (Stability AI or Replicate)."""
        thumbnail_concept = content.get("thumbnail_concept", {})
        image_prompt = thumbnail_concept.get("image_prompt", content.get("title", ""))

        if settings.image_provider == "stability":
            return await self._stability_images(image_prompt, video_id)
        elif settings.image_provider == "replicate":
            return await self._replicate_images(image_prompt, video_id)

        return []

    async def _stability_images(self, prompt: str, video_id: str) -> list[Path]:
        """Generate images using Stability AI."""
        import httpx

        url = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"
        headers = {
            "Authorization": f"Bearer {settings.stability_api_key}",
            "Content-Type": "application/json",
        }

        image_paths = []
        for i in range(5):
            response = httpx.post(
                url,
                headers=headers,
                json={
                    "text_prompts": [{"text": prompt, "weight": 1}],
                    "cfg_scale": 7,
                    "width": self.width,
                    "height": self.height,
                    "samples": 1,
                    "steps": 30,
                },
                timeout=60,
            )

            if response.status_code == 200:
                data = response.json()
                img_path = self.image_dir / f"{video_id}_img_{i}.png"
                import base64
                with open(img_path, "wb") as f:
                    f.write(base64.b64decode(data["artifacts"][0]["base64"]))
                image_paths.append(img_path)

            await asyncio.sleep(1)

        return image_paths

    async def _replicate_images(self, prompt: str, video_id: str) -> list[Path]:
        """Generate images using Replicate (Flux)."""
        import replicate

        image_paths = []
        for i in range(3):
            output = replicate.run(
                "black-forest-labs/flux-schnell",
                input={
                    "prompt": prompt,
                    "width": self.width,
                    "height": self.height,
                    "num_outputs": 1,
                },
            )
            if output:
                import httpx
                img_data = httpx.get(str(output[0])).content
                img_path = self.image_dir / f"{video_id}_img_{i}.png"
                with open(img_path, "wb") as f:
                    f.write(img_data)
                image_paths.append(img_path)

            await asyncio.sleep(2)

        return image_paths

    async def _generate_fallback_visuals(self, content: dict, video_id: str) -> list[Path]:
        """Generate simple gradient backgrounds as fallback."""
        from PIL import Image, ImageDraw, ImageFont

        image_paths = []
        num_images = 5

        colors = [
            ((25, 25, 112), (70, 130, 180)),   # Midnight to Steel Blue
            ((139, 0, 0), (255, 69, 0)),          # Dark Red to Orange Red
            ((0, 100, 0), (34, 139, 34)),          # Dark Green to Forest Green
            ((75, 0, 130), (138, 43, 226)),        # Indigo to Blue Violet
            ((128, 0, 32), (220, 20, 60)),         # Burgundy to Crimson
        ]

        for i in range(num_images):
            img = Image.new("RGB", (self.width, self.height))
            draw = ImageDraw.Draw(img)

            c1, c2 = colors[i % len(colors)]

            # Create gradient
            for y in range(self.height):
                r = int(c1[0] + (c2[0] - c1[0]) * y / self.height)
                g = int(c1[1] + (c2[1] - c1[1]) * y / self.height)
                b = int(c1[2] + (c2[2] - c1[2]) * y / self.height)
                draw.line([(0, y), (self.width, y)], fill=(r, g, b))

            img_path = self.image_dir / f"{video_id}_bg_{i}.png"
            img.save(img_path)
            image_paths.append(img_path)

        logger.info(f"Generated {len(image_paths)} fallback visuals")
        return image_paths

    async def _generate_thumbnail(self, content: dict, video_id: str) -> Path:
        """Generate a thumbnail image."""
        from PIL import Image, ImageDraw, ImageFont

        title = content.get("title", "")
        concept = content.get("thumbnail_concept", {})
        text_overlay = concept.get("text_overlay", title[:30])

        # Create thumbnail
        thumb_width, thumb_height = 1280, 720
        img = Image.new("RGB", (thumb_width, thumb_height), (20, 20, 60))
        draw = ImageDraw.Draw(img)

        # Gradient background
        for y in range(thumb_height):
            r = int(20 + 40 * y / thumb_height)
            g = int(20 + 20 * y / thumb_height)
            b = int(60 + 80 * y / thumb_height)
            draw.line([(0, y), (thumb_width, y)], fill=(r, g, b))

        # Add accent rectangle
        draw.rectangle(
            [50, thumb_height // 2 - 80, thumb_width - 50, thumb_height // 2 + 80],
            fill=(255, 50, 50, 180),
        )

        # Add text
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 60)
        except (IOError, OSError):
            font = ImageFont.load_default()

        # Center text
        bbox = draw.textbbox((0, 0), text_overlay.upper(), font=font)
        text_width = bbox[2] - bbox[0]
        x = (thumb_width - text_width) // 2
        y = thumb_height // 2 - 30

        draw.text((x, y), text_overlay.upper(), fill=(255, 255, 255), font=font)

        thumb_path = self.thumb_dir / f"{video_id}_thumb.jpg"
        img.save(thumb_path, "JPEG", quality=95)

        logger.info(f"Thumbnail generated: {thumb_path}")
        return thumb_path

    async def _build_video(
        self,
        audio_path: Path,
        image_paths: list[Path],
        title: str,
        video_id: str,
    ) -> Path:
        """Build video using FFmpeg with images and audio."""
        import subprocess

        output_path = self.output_dir / f"{video_id}_final.mp4"

        # Get audio duration
        duration = await self._get_media_duration(audio_path)

        if not image_paths:
            # Create solid color video
            cmd = [
                "ffmpeg", "-y",
                "-f", "lavfi", "-i", f"color=c=0x1a1a3e:s={self.width}x{self.height}:d={duration}",
                "-i", str(audio_path),
                "-c:v", "libx264",
                "-preset", "fast",
                "-crf", "23",
                "-c:a", "aac",
                "-b:a", "192k",
                "-shortest",
                str(output_path),
            ]
        elif len(image_paths) == 1:
            # Single image for entire video
            cmd = [
                "ffmpeg", "-y",
                "-loop", "1",
                "-i", str(image_paths[0]),
                "-i", str(audio_path),
                "-c:v", "libx264",
                "-tune", "stillimage",
                "-preset", "fast",
                "-crf", "23",
                "-c:a", "aac",
                "-b:a", "192k",
                "-pix_fmt", "yuv420p",
                "-shortest",
                str(output_path),
            ]
        else:
            # Multiple images with transitions
            cmd = await self._build_slideshow_cmd(image_paths, audio_path, duration, output_path)

        logger.info(f"Running FFmpeg: {' '.join(cmd[:10])}...")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)

        if result.returncode != 0:
            logger.error(f"FFmpeg error: {result.stderr}")
            raise RuntimeError(f"FFmpeg failed: {result.stderr[:500]}")

        logger.info(f"Video built: {output_path}")
        return output_path

    async def _build_slideshow_cmd(
        self,
        image_paths: list[Path],
        audio_path: Path,
        duration: float,
        output_path: Path,
    ) -> list[str]:
        """Build FFmpeg command for slideshow with transitions."""
        num_images = len(image_paths)
        img_duration = duration / num_images
        trans_dur = settings.transition_duration

        # Create input list
        inputs = []
        for img in image_paths:
            inputs.extend(["-loop", "1", "-t", str(img_duration), "-i", str(img)])
        inputs.extend(["-i", str(audio_path)])

        # Build filter complex for crossfade transitions
        filter_parts = []
        for i in range(num_images):
            filter_parts.append(f"[{i}:v]scale={self.width}:{self.height},setpts=PTS-STARTPTS[v{i}]")

        if num_images > 1:
            # Simple concat without complex transitions for reliability
            concat_inputs = "".join(f"[v{i}]" for i in range(num_images))
            filter_parts.append(f"{concat_inputs}concat=n={num_images}:v=1:a=0[outv]")
            filter_complex = ";".join(filter_parts)

            cmd = ["ffmpeg", "-y"] + inputs + [
                "-filter_complex", filter_complex,
                "-map", "[outv]",
                "-map", f"{num_images}:a",
                "-c:v", "libx264",
                "-preset", "fast",
                "-crf", "23",
                "-c:a", "aac",
                "-b:a", "192k",
                "-pix_fmt", "yuv420p",
                str(output_path),
            ]
        else:
            cmd = ["ffmpeg", "-y"] + inputs + [
                "-c:v", "libx264",
                "-preset", "fast",
                "-crf", "23",
                "-c:a", "copy",
                "-pix_fmt", "yuv420p",
                str(output_path),
            ]

        return cmd

    async def _add_subtitles(
        self,
        video_path: Path,
        script: str,
        video_id: str,
    ) -> Path:
        """Add burned-in subtitles to the video."""
        import subprocess

        # Generate SRT file
        srt_path = self.temp_dir / f"{video_id}.srt"
        await self._generate_srt(script, srt_path)

        output_path = self.output_dir / f"{video_id}_subtitled.mp4"

        # Style configuration
        style_configs = {
            "bold_yellow": "FontName=Arial,FontSize=36,PrimaryColour=&H00FFFF&,Bold=1,BorderStyle=3,Outline=2,Shadow=1,MarginV=40",
            "white_black": "FontName=Arial,FontSize=36,PrimaryColour=&HFFFFFF&,BorderStyle=3,Outline=2,Shadow=2,MarginV=40",
            "default": "FontName=Arial,FontSize=32,PrimaryColour=&HFFFFFF&,BorderStyle=3,Outline=1,MarginV=30",
        }

        style = style_configs.get(settings.subtitle_style, style_configs["default"])

        # Escape path for FFmpeg
        srt_path_escaped = str(srt_path).replace("\\", "/").replace(":", "\\\\:")

        cmd = [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-vf", f"subtitles='{srt_path_escaped}':force_style='{style}'",
            "-c:a", "copy",
            "-preset", "fast",
            str(output_path),
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            if result.returncode == 0:
                logger.info(f"Subtitles added: {output_path}")
                return output_path
            else:
                logger.warning(f"Subtitle burn failed: {result.stderr[:200]}, returning original video")
                return video_path
        except Exception as e:
            logger.warning(f"Subtitle error: {e}, returning original video")
            return video_path

    async def _generate_srt(self, script: str, srt_path: Path):
        """Generate SRT subtitle file from script."""
        # Simple SRT generation - splits by sentences
        sentences = []
        current = ""
        for char in script:
            current += char
            if char in ".!?" and len(current) > 20:
                sentences.append(current.strip())
                current = ""
        if current.strip():
            sentences.append(current.strip())

        # Estimate timing (average speaking rate: 150 words/min = 2.5 words/sec)
        words_per_second = 2.5
        current_time = 0.0

        with open(srt_path, "w", encoding="utf-8") as f:
            for i, sentence in enumerate(sentences, 1):
                word_count = len(sentence.split())
                duration = word_count / words_per_second

                start_time = current_time
                end_time = current_time + duration

                start_str = self._format_srt_time(start_time)
                end_str = self._format_srt_time(end_time)

                f.write(f"{i}\n")
                f.write(f"{start_str} --> {end_str}\n")
                f.write(f"{sentence}\n\n")

                current_time = end_time

    def _format_srt_time(self, seconds: float) -> str:
        """Format seconds to SRT time format."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    async def _get_media_duration(self, path: Path) -> float:
        """Get media file duration."""
        import subprocess

        try:
            result = subprocess.run(
                [
                    "ffprobe", "-v", "error",
                    "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1",
                    str(path),
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            return float(result.stdout.strip())
        except (ValueError, subprocess.TimeoutExpired):
            return 600.0  # Default 10 minutes


video_creator = VideoCreator()
