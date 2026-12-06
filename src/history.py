"""Persistence helpers for deduplicating topics and quotes across runs."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from src.config import HISTORY_FILE

MAX_HISTORY_ENTRIES = 120


def load_history() -> dict[str, Any]:
    """Load run history from disk, returning defaults if missing or invalid."""
    if not HISTORY_FILE.exists():
        return {"used_topics": [], "used_quote_hashes": [], "uploads": []}
    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        return {
            "used_topics": list(data.get("used_topics", [])),
            "used_quote_hashes": list(data.get("used_quote_hashes", [])),
            "uploads": list(data.get("uploads", [])),
        }
    except (json.JSONDecodeError, OSError):
        return {"used_topics": [], "used_quote_hashes": [], "uploads": []}


def quote_hash(hindi_quote: str) -> str:
    """Return a short stable digest for a Hindi quote to prevent repeats."""
    normalized = " ".join(hindi_quote.strip().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]


def record_run(
    topic: str,
    hindi_quote: str,
    title: str,
    video_id: str | None = None,
) -> None:
    """Append the generated Short to history and trim old entries."""
    history = load_history()
    digest = quote_hash(hindi_quote)

    if topic and topic not in history["used_topics"]:
        history["used_topics"].append(topic)
    if digest not in history["used_quote_hashes"]:
        history["used_quote_hashes"].append(digest)

    history["uploads"].append(
        {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "topic": topic,
            "quote_hash": digest,
            "title": title,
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
