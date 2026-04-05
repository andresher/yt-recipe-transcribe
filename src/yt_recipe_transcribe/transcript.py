"""YouTube transcript and metadata extraction."""

import re
from urllib.parse import parse_qs, urlparse

import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi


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
    """Extract metadata from a YouTube video using yt-dlp.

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
        "channel": info.get("channel"),
        "thumbnail": info.get("thumbnail"),
        "url": info.get("webpage_url", url),
    }
