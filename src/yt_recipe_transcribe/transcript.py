"""Video transcript and metadata extraction (YouTube + TikTok)."""

import re
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi


def detect_platform(url: str) -> str:
    """Detect the video platform from a URL.

    Returns "youtube", "tiktok", or raises ValueError.
    """
    parsed = urlparse(url)
    hostname = parsed.hostname or ""

    if hostname in ("www.youtube.com", "youtube.com", "m.youtube.com", "youtu.be", "www.youtu.be"):
        return "youtube"

    if "tiktok.com" in hostname:
        return "tiktok"

    raise ValueError(f"Unsupported platform for URL: {url}")


def extract_video_id(url: str) -> str:
    """Extract the video ID from a YouTube URL.

    Supports youtube.com/watch?v=ID, youtu.be/ID, and youtube.com/shorts/ID.

    Raises:
        ValueError: If the URL format is not recognized.
    """
    parsed = urlparse(url)

    if parsed.hostname in ("www.youtube.com", "youtube.com", "m.youtube.com"):
        if parsed.path == "/watch":
            qs = parse_qs(parsed.query)
            if "v" in qs:
                return qs["v"][0]
        match = re.match(r"^/shorts/([a-zA-Z0-9_-]{11})$", parsed.path)
        if match:
            return match.group(1)

    if parsed.hostname in ("youtu.be", "www.youtu.be"):
        video_id = parsed.path.lstrip("/")
        if video_id:
            return video_id

    raise ValueError(f"Could not extract video ID from URL: {url}")


def get_transcript(video_id: str, lang: str = "en") -> str:
    """Fetch the transcript for a YouTube video and return it as a single string.

    Args:
        video_id: The YouTube video ID.
        lang: Language code for the transcript (e.g. "en", "es", "fr").

    Raises:
        ValueError: If transcripts are disabled or no transcript is found.
    """
    try:
        api = YouTubeTranscriptApi()
        result = api.fetch(video_id, languages=[lang, "en"])
        return " ".join(snippet.text for snippet in result.snippets)
    except Exception as e:
        raise ValueError(
            f"Could not fetch transcript for video '{video_id}': {e}"
        )


def get_video_metadata(url: str) -> dict:
    """Extract metadata from a video using yt-dlp.

    Works with YouTube and TikTok URLs.
    Returns a dict with keys: title, description, channel, thumbnail, url.
    """
    ydl_opts = {
        "quiet": True,
        "skip_download": True,
        "no_warnings": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

    return {
        "title": info.get("title"),
        "description": info.get("description"),
        "channel": info.get("creator") or info.get("uploader") or info.get("channel"),
        "thumbnail": info.get("thumbnail"),
        "url": info.get("webpage_url", url),
    }


def get_tiktok_content(url: str) -> str:
    """Extract recipe content from a TikTok video.

    First checks if the description has enough content (ingredients/instructions).
    If not, falls back to audio transcription via faster-whisper.
    """
    metadata = get_video_metadata(url)
    description = metadata.get("description", "")

    # If description has substantial recipe content, use it directly
    if _has_recipe_content(description):
        return description

    # Fall back to audio transcription
    return transcribe_audio(url)


def _has_recipe_content(text: str) -> bool:
    """Check if text contains enough recipe-like content to be useful."""
    if len(text) < 100:
        return False
    # Look for recipe indicators in any language
    indicators = [
        r"ingredient",
        r"instruction",
        r"ingredientes",
        r"instrucciones",
        r"\d+\s*(cup|tsp|tbsp|oz|lb|g|ml|taza|cda|cdta)",
        r"(preheat|heat|cook|bake|mix|stir|calienta|cocina|mezcla)",
    ]
    matches = sum(1 for pat in indicators if re.search(pat, text, re.IGNORECASE))
    return matches >= 2


def _find_ffmpeg() -> str | None:
    """Find ffmpeg binary, checking common install locations on Windows."""
    import shutil

    path = shutil.which("ffmpeg")
    if path:
        return str(Path(path).parent)

    # Check winget install location
    winget_dir = Path.home() / "AppData/Local/Microsoft/WinGet/Packages"
    if winget_dir.exists():
        for ffmpeg_exe in winget_dir.rglob("ffmpeg.exe"):
            return str(ffmpeg_exe.parent)

    return None


def download_audio(url: str) -> Path:
    """Download audio from a video URL using yt-dlp. Returns path to audio file."""
    tmp_dir = tempfile.mkdtemp()
    output_path = str(Path(tmp_dir) / "audio.%(ext)s")

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "format": "bestaudio/best",
        "outtmpl": output_path,
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "128",
        }],
    }

    ffmpeg_path = _find_ffmpeg()
    if ffmpeg_path:
        ydl_opts["ffmpeg_location"] = ffmpeg_path

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

    # Find the downloaded file
    audio_files = list(Path(tmp_dir).glob("audio.*"))
    if not audio_files:
        raise ValueError(f"Failed to download audio from: {url}")
    return audio_files[0]


def transcribe_audio(url: str) -> str:
    """Download and transcribe audio from a video URL using faster-whisper."""
    from faster_whisper import WhisperModel

    audio_path = download_audio(url)

    try:
        model = WhisperModel("base", device="cpu", compute_type="int8")
        segments, _info = model.transcribe(str(audio_path))
        transcript = " ".join(segment.text.strip() for segment in segments)
    finally:
        audio_path.unlink(missing_ok=True)
        audio_path.parent.rmdir()

    if not transcript.strip():
        raise ValueError("Audio transcription produced no text.")

    return transcript
