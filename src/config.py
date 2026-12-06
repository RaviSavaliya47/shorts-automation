"""Configuration settings loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"
BACKGROUNDS_DIR = ASSETS_DIR / "backgrounds"
MUSIC_DIR = ASSETS_DIR / "music"
OUTPUT_DIR = BASE_DIR / "output"

HISTORY_FILE = DATA_DIR / "history.json"
FALLBACK_QUOTES_FILE = DATA_DIR / "fallback_quotes.json"


@dataclass(frozen=True)
class Settings:
    """Runtime configuration for the Shorts pipeline."""

    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    pexels_api_key: str = os.getenv("PEXELS_API_KEY", "").strip()
    pixabay_api_key: str = os.getenv("PIXABAY_API_KEY", "").strip()
    prefer_stock_api: bool = os.getenv("PREFER_STOCK_API", "false").strip().lower() in {"1", "true", "yes"}

    youtube_client_id: str = os.getenv("YOUTUBE_CLIENT_ID", "").strip()
    youtube_client_secret: str = os.getenv("YOUTUBE_CLIENT_SECRET", "").strip()
    youtube_refresh_token: str = os.getenv("YOUTUBE_REFRESH_TOKEN", "").strip()
    youtube_privacy_status: str = os.getenv("YOUTUBE_PRIVACY_STATUS", "public").strip().lower()
    youtube_category_id: str = os.getenv("YOUTUBE_CATEGORY_ID", "22").strip()

    video_width: int = 1080
    video_height: int = 1920
    video_fps: int = 30
    video_duration: int = int(os.getenv("VIDEO_DURATION") or "18")
    video_language: str = (os.getenv("VIDEO_LANGUAGE") or "auto").strip().lower()
    dry_run: bool = os.getenv("DRY_RUN", "false").strip().lower() in {"1", "true", "yes"}


def load_settings() -> Settings:
    """Return validated runtime settings and ensure required directories exist."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    BACKGROUNDS_DIR.mkdir(parents=True, exist_ok=True)
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return Settings()
