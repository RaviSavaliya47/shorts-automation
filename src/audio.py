"""Copyright-safe royalty-free audio preparation using local tracks or ambient synthesis."""

from __future__ import annotations

import random
import subprocess
from pathlib import Path

from src.config import MUSIC_DIR

AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg", ".aac"}


def _run_ffmpeg(args: list[str]) -> None:
    """Run an FFmpeg command and raise on failure with stderr context."""
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg audio error: {result.stderr.strip()}")


def _get_audio_duration(path: Path) -> float:
    """Probe audio duration in seconds using ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return float(result.stdout.strip())
    except ValueError:
        return 0.0


def prepare_background_audio(duration: int, work_dir: Path) -> Path:
    """Prepare a copyright-free devotional audio clip trimmed and faded to duration."""
    out_audio = work_dir / "bg_audio.m4a"
    fade_out_start = max(1.0, duration - 2.0)

    local_tracks = [
        p for p in MUSIC_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in AUDIO_EXTENSIONS
    ]

    if local_tracks:
        track = random.choice(local_tracks)
        print(f"[audio] Using royalty-free local track: {track.name}")
        track_dur = _get_audio_duration(track)
        start_sec = 0.0
        if track_dur > duration + 5:
            start_sec = round(random.uniform(0.0, track_dur - duration - 2.0), 2)

        filter_chain = (
            f"volume=0.45,"
            f"afade=t=in:st=0:d=1.5,"
            f"afade=t=out:st={fade_out_start:.2f}:d=2.0"
        )
        _run_ffmpeg(
            [
                "-ss",
                str(start_sec),
                "-t",
                str(duration),
                "-i",
                str(track),
                "-af",
                filter_chain,
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                str(out_audio),
            ]
        )
        return out_audio

    # Zero-copyright synthesized meditative Sa-Pa-Sa tanpura-style ambient drone fallback
    print("[audio] No files in assets/music/; generating peaceful copyright-free ambient drone.")
    filter_complex = (
        f"sine=frequency=130.81:duration={duration}[s1];"
        f"sine=frequency=196.00:duration={duration}[s2];"
        f"sine=frequency=261.63:duration={duration}[s3];"
        f"sine=frequency=329.63:duration={duration}[s4];"
        "[s1][s2][s3][s4]amix=inputs=4:weights=0.45 0.25 0.20 0.10,"
        "lowpass=f=650,"
        "aecho=0.8:0.85:60:0.35,"
        "volume=0.22,"
        f"afade=t=in:st=0:d=2.0,afade=t=out:st={fade_out_start:.2f}:d=2.0[aout]"
    )
    _run_ffmpeg(
        [
            "-filter_complex",
            filter_complex,
            "-map",
            "[aout]",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            str(out_audio),
        ]
    )
    return out_audio
