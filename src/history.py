"""Persistence helpers for deduplicating topics, quotes, languages, and backgrounds."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from src.config import HISTORY_FILE

MAX_HISTORY_ENTRIES = 120


def load_history() -> dict[str, Any]:
    """Load run history from disk, returning defaults if missing or invalid."""
    defaults: dict[str, Any] = {
        "last_language": None,
        "last_background": None,
        "used_topics": [],
        "used_quote_hashes": [],
        "uploads": [],
    }
    if not HISTORY_FILE.exists():
        return defaults
    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        return {
            "last_language": data.get("last_language"),
            "last_background": data.get("last_background"),
            "used_topics": list(data.get("used_topics", [])),
            "used_quote_hashes": list(data.get("used_quote_hashes", [])),
            "uploads": list(data.get("uploads", [])),
        }
    except (json.JSONDecodeError, OSError):
        return defaults


def quote_hash(quote_text: str) -> str:
    """Return a short stable digest for a quote to prevent repeats."""
    normalized = " ".join(quote_text.strip().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]


def pick_next_language(configured_language: str, last_language: str | None) -> str:
    """Return 'hindi' or 'english', alternating automatically when set to 'auto'."""
    if configured_language in {"hindi", "english"}:
        return configured_language
    return "english" if last_language == "hindi" else "hindi"


def record_run(
    topic: str,
    language: str,
    quote_text: str,
    title: str,
    background_name: str,
    video_id: str | None = None,
) -> None:
    """Append the generated Short to history and trim old entries."""
    history = load_history()
    digest = quote_hash(quote_text)

    if topic and topic not in history["used_topics"]:
        history["used_topics"].append(topic)
    if digest not in history["used_quote_hashes"]:
        history["used_quote_hashes"].append(digest)

    history["last_language"] = language
    history["last_background"] = background_name
    history["uploads"].append(
        {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "language": language,
            "topic": topic,
            "quote_hash": digest,
            "title": title,
            "background": background_name,
            "video_id": video_id,
        }
    )

    history["used_topics"] = history["used_topics"][-MAX_HISTORY_ENTRIES:]
    history["used_quote_hashes"] = history["used_quote_hashes"][-MAX_HISTORY_ENTRIES:]
    history["uploads"] = history["uploads"][-MAX_HISTORY_ENTRIES:]

    HISTORY_FILE.write_text(
        json.dumps(history, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
