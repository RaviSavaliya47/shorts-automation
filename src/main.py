"""End-to-end daily automation pipeline for Premanand Maharaj YouTube Shorts."""

from __future__ import annotations

import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from src.audio import prepare_background_audio
from src.config import OUTPUT_DIR, load_settings
from src.content_gen import generate_short_content
from src.history import load_history, pick_next_language, record_run
from src.media import acquire_background_image
from src.research import research_trending_topic
from src.video_gen import render_short_video
from src.youtube_upload import upload_short


def run_pipeline() -> int:
    """Execute research -> single-language quote -> media/audio -> video -> upload."""
    settings = load_settings()
    history = load_history()

    language = pick_next_language(settings.video_language, history.get("last_language"))
    print(f"[pipeline] Selected on-screen language: {language}")

    print("[pipeline] Step 1/5: Researching trending devotional topics...")
    research = research_trending_topic(history["used_topics"])
    print(f"[pipeline] Chosen topic: {research.topic}")

    print(f"[pipeline] Step 2/5: Generating {language} quote & spiritual message...")
    content = generate_short_content(
        settings,
        research,
        language,
        history["used_quote_hashes"],
    )
    print(f"[pipeline] Title: {content.title}")

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    output_video = OUTPUT_DIR / f"short_{language}_{timestamp}.mp4"
    metadata_file = OUTPUT_DIR / f"short_{language}_{timestamp}.json"

    with tempfile.TemporaryDirectory(prefix="short_work_") as tmp:
        work_dir = Path(tmp)

        print("[pipeline] Step 3/5: Acquiring Krishna/Vrindavan background & Bansuri audio...")
        bg_path, bg_name = acquire_background_image(
            settings,
            content.image_query,
            work_dir,
            last_background=history.get("last_background"),
        )
        audio_path = prepare_background_audio(settings.video_duration, work_dir)

        print("[pipeline] Step 4/5: Rendering 1080x1920 YouTube Short...")
        render_short_video(settings, content, bg_path, audio_path, work_dir, output_video)

    metadata_file.write_text(
        json.dumps(
            {
                "language": content.language,
                "topic": content.topic,
                "title": content.title,
                "quote_text": content.quote_text,
                "message_text": content.message_text,
                "description": content.description,
                "hashtags": content.hashtags,
                "background": bg_name,
                "video_file": str(output_video),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"[pipeline] Video rendered at: {output_video}")

    video_id: str | None = None
    if settings.dry_run:
        print("[pipeline] Step 5/5: DRY_RUN=true — skipping YouTube upload.")
    else:
        print("[pipeline] Step 5/5: Uploading Short to YouTube...")
        video_id = upload_short(settings, output_video, content)

    record_run(
        topic=content.topic,
        language=content.language,
        quote_text=content.quote_text,
        title=content.title,
        background_name=bg_name,
        video_id=video_id,
    )
    print("[pipeline] Done.")
    return 0


if __name__ == "__main__":
    sys.exit(run_pipeline())
