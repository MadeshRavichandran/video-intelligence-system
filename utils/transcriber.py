import os
import tempfile
from pathlib import Path


# ── STT: OpenAI Whisper API ───────────────────────────────────────────────────

def transcribe_with_whisper_api(audio_path: str) -> str:
    """Transcribe using OpenAI Whisper API (paid, fast, accurate)."""
    from openai import OpenAI
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    audio_path = Path(audio_path)
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    with open(audio_path, "rb") as f:
        transcript = client.audio.transcriptions.create(
            model="whisper-1",
            file=f,
            response_format="text"
        )
    return transcript


# ── STT: faster-whisper (free, local) ────────────────────────────────────────

def transcribe_with_faster_whisper(audio_path: str, model_size: str = "base") -> str:
    """Transcribe locally using faster-whisper (free, no API key needed).

    Model sizes vs speed/accuracy tradeoff:
      tiny   — fastest, lowest accuracy (~39M params)
      base   — good balance for most content (default)
      small  — better accuracy, still fast
      medium — high accuracy, slower
      large  — best accuracy, slowest (needs ~10GB RAM)

    First run downloads the model (~150MB for base). Cached after that.
    """
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise ImportError(
            "faster-whisper is not installed. Run:\n"
            "  pip install faster-whisper\n"
            "Note: also requires ffmpeg on your system PATH."
        )

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, info = model.transcribe(str(audio_path), beam_size=5)
    transcript = " ".join(seg.text.strip() for seg in segments)
    return transcript


# ── Router ────────────────────────────────────────────────────────────────────

def transcribe_audio(audio_path: str, stt_provider: str = "whisper_api") -> str:
    """Route to the correct STT provider.

    stt_provider options:
      'whisper_api'      — OpenAI Whisper API (requires OPENAI_API_KEY, costs ~$0.006/min)
      'faster_whisper'   — Local faster-whisper (free, runs on CPU, no API key needed)
    """
    if stt_provider == "faster_whisper":
        model_size = os.getenv("FASTER_WHISPER_MODEL", "base")
        return transcribe_with_faster_whisper(audio_path, model_size)
    return transcribe_with_whisper_api(audio_path)


# ── Audio / Video helpers ─────────────────────────────────────────────────────

def extract_audio_from_video(video_path: str) -> str:
    """Extract audio from video file using pydub. Returns path to .mp3 file."""
    from pydub import AudioSegment
    video_path = Path(video_path)
    audio_output = video_path.with_suffix(".mp3")
    audio = AudioSegment.from_file(str(video_path))
    audio.export(str(audio_output), format="mp3")
    return str(audio_output)


def download_youtube_audio(url: str, output_dir: str):
    """Download audio from YouTube. Returns (audio_path, title).

    Tries 3 strategies to bypass YouTube 403 blocks:
      1. Chrome impersonation
      2. Android client
      3. iOS client
    """
    import yt_dlp

    output_template = os.path.join(output_dir, "%(title)s.%(ext)s")
    base_pp = [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}]

    cookies_path = os.getenv("YOUTUBE_COOKIES_PATH")
    extra = {"cookiefile": cookies_path} if cookies_path and os.path.exists(cookies_path) else {}

    strategies = [
        {
            "format": "bestaudio/best", "outtmpl": output_template,
            "postprocessors": base_pp, "quiet": True,
            "impersonate": "chrome",
            "http_headers": {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                ),
                "Accept-Language": "en-US,en;q=0.9",
            },
            **extra,
        },
        {
            "format": "bestaudio/best", "outtmpl": output_template,
            "postprocessors": base_pp, "quiet": True,
            "extractor_args": {"youtube": {"player_client": ["android"]}},
            **extra,
        },
        {
            "format": "bestaudio/best", "outtmpl": output_template,
            "postprocessors": base_pp, "quiet": True,
            "extractor_args": {"youtube": {"player_client": ["ios"]}},
            **extra,
        },
    ]

    last_error = None
    for ydl_opts in strategies:
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                title = info.get("title", "video")
                filename = ydl.prepare_filename(info)
                audio_path = Path(filename).with_suffix(".mp3")
                return str(audio_path), title
        except Exception as e:
            last_error = e
            continue

    raise RuntimeError(
        f"All download strategies failed. Last error: {last_error}\n\n"
        "Tip: Export cookies from Chrome using 'Get cookies.txt LOCALLY', "
        "save as 'cookies.txt' in the project root, and set "
        "YOUTUBE_COOKIES_PATH=cookies.txt in your .env"
    )
