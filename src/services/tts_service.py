"""
Text-to-Speech Service - ElevenLabs (primary) + Edge-TTS (fallback).
"""

import asyncio
import random
from pathlib import Path
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import settings


class TTSService:
    """Text-to-Speech with ElevenLabs primary and Edge-TTS fallback."""

    def __init__(self):
        self.language = settings.tts_language
        self.output_dir = Path("data/audio")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=4, max=30))
    async def generate_audio(
        self,
        text: str,
        output_filename: str = "narration.mp3",
        use_elevenlabs: bool = True,
    ) -> Path:
        """Generate audio from text."""
        output_path = self.output_dir / output_filename

        if use_elevenlabs and settings.elevenlabs_api_key:
            try:
                return await self._elevenlabs_tts(text, output_path)
            except Exception as e:
                logger.warning(f"ElevenLabs failed: {e}, falling back to Edge-TTS")

        return await self._edge_tts(text, output_path)

    async def _elevenlabs_tts(self, text: str, output_path: Path) -> Path:
        """Generate audio using ElevenLabs API."""
        from elevenlabs import ElevenLabs

        client = ElevenLabs(api_key=settings.elevenlabs_api_key)

        # Split long text into chunks (ElevenLabs has character limits)
        chunks = self._split_text(text, max_chars=4000)

        if len(chunks) == 1:
            audio = client.generate(
                text=text,
                voice=settings.elevenlabs_voice_id,
                model="eleven_multilingual_v2",
            )
            with open(output_path, "wb") as f:
                f.write(audio)
        else:
            # Generate chunks and concatenate
            chunk_files = []
            for i, chunk in enumerate(chunks):
                chunk_path = self.output_dir / f"chunk_{i}.mp3"
                audio = client.generate(
                    text=chunk,
                    voice=settings.elevenlabs_voice_id,
                    model="eleven_multilingual_v2",
                )
                with open(chunk_path, "wb") as f:
                    f.write(audio)
                chunk_files.append(chunk_path)

            # Concatenate chunks
            await self._concatenate_audio(chunk_files, output_path)

            # Clean up chunks
            for f in chunk_files:
                f.unlink(missing_ok=True)

        logger.info(f"ElevenLabs audio generated: {output_path}")
        return output_path

    async def _edge_tts(self, text: str, output_path: Path) -> Path:
        """Generate audio using Edge-TTS (free)."""
        import edge_tts

        # Map language to Edge TTS voice
        voice_map = {
            "es-MX": "es-MX-DaliaNeural",
            "es-ES": "es-ES-ElviraNeural",
            "en-US": "en-US-AriaNeural",
            "en-GB": "en-GB-SoniaNeural",
        }

        voice = voice_map.get(self.language, "es-MX-DaliaNeural")

        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(output_path))

        logger.info(f"Edge-TTS audio generated: {output_path}")
        return output_path

    async def generate_segmented_audio(
        self,
        segments: list[dict],
        base_filename: str = "narration",
    ) -> list[dict]:
        """Generate audio for each script segment with timing info."""
        audio_segments = []

        for i, segment in enumerate(segments):
            text = segment.get("content", segment.get("text", ""))
            if not text:
                continue

            filename = f"{base_filename}_seg_{i:03d}.mp3"
            output_path = await self.generate_audio(text, filename)

            # Get duration
            duration = await self._get_audio_duration(output_path)

            audio_segments.append({
                **segment,
                "audio_path": str(output_path),
                "duration": duration,
            })

            # Small delay between segments to avoid rate limiting
            await asyncio.sleep(random.uniform(0.5, 2))

        return audio_segments

    async def _get_audio_duration(self, audio_path: Path) -> float:
        """Get audio duration in seconds."""
        try:
            from mutagen.mp3 import MP3
            audio = MP3(str(audio_path))
            return audio.info.length
        except ImportError:
            # Fallback: use ffprobe
            import subprocess
            result = subprocess.run(
                [
                    "ffprobe", "-v", "error",
                    "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1",
                    str(audio_path),
                ],
                capture_output=True,
                text=True,
            )
            try:
                return float(result.stdout.strip())
            except ValueError:
                return 0.0

    async def _concatenate_audio(self, input_files: list[Path], output_path: Path):
        """Concatenate multiple audio files."""
        try:
            from pydub import AudioSegment

            combined = AudioSegment.empty()
            for f in input_files:
                audio = AudioSegment.from_mp3(str(f))
                combined += audio

            combined.export(str(output_path), format="mp3")
        except ImportError:
            # Fallback: use ffmpeg
            import subprocess
            file_list = self.output_dir / "concat_list.txt"
            with open(file_list, "w") as f:
                for input_file in input_files:
                    f.write(f"file '{input_file}'\n")

            subprocess.run([
                "ffmpeg", "-y", "-f", "concat", "-safe", "0",
                "-i", str(file_list),
                "-c", "copy", str(output_path),
            ], check=True)

            file_list.unlink(missing_ok=True)

    def _split_text(self, text: str, max_chars: int = 4000) -> list[str]:
        """Split text into chunks at sentence boundaries."""
        if len(text) <= max_chars:
            return [text]

        chunks = []
        current = ""

        sentences = text.replace(". ", ".|").replace("! ", "!|").replace("? ", "?|").split("|")

        for sentence in sentences:
            if len(current) + len(sentence) <= max_chars:
                current += sentence
            else:
                if current:
                    chunks.append(current)
                current = sentence

        if current:
            chunks.append(current)

        return chunks


tts_service = TTSService()
