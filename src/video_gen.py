"""Render 1080x1920 Hindi/Gujarati/English devotional YouTube Shorts with Pango + FFmpeg."""

from __future__ import annotations

import html
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

from src.config import Settings
from src.content_gen import ShortContent


def _create_card_overlay(width: int, height: int, out_path: Path) -> Path:
    """Create a translucent dark devotional glass card with golden border."""
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Subtle top & bottom gradient scrim
    for y in range(280):
        alpha = int(130 * (1 - y / 280))
        draw.line([(0, y), (width, y)], fill=(10, 6, 20, alpha))
    for y in range(height - 260, height):
        alpha = int(150 * ((y - (height - 260)) / 260))
        draw.line([(0, y), (width, y)], fill=(10, 6, 20, alpha))

    # Central devotional card
    margin_x = 68
    card_top = 240
    card_bottom = 1660
    card_box = [margin_x, card_top, width - margin_x, card_bottom]

    draw.rounded_rectangle(card_box, radius=42, fill=(14, 10, 24, 178))
    draw.rounded_rectangle(card_box, radius=42, outline=(245, 196, 92, 205), width=4)

    inner_box = [margin_x + 14, card_top + 14, width - margin_x - 14, card_bottom - 14]
    draw.rounded_rectangle(inner_box, radius=32, outline=(245, 196, 92, 70), width=2)

    # Subtle golden dividers between header, Hindi, Gujarati, and English sections
    for div_y in (405, 815, 1225):
        draw.line(
            [(width // 2 - 220, div_y), (width // 2 + 220, div_y)],
            fill=(245, 196, 92, 130),
            width=2,
        )

    overlay.save(out_path, format="PNG")
    return out_path


def _render_pango_text(
    markup_text: str,
    out_path: Path,
    font_desc: str,
    width_px: int,
) -> Path:
    """Render Pango markup text with proper Indic shaping (Devanagari & Gujarati) to transparent PNG."""
    if not shutil.which("pango-view"):
        raise RuntimeError(
            "pango-view is required for proper Hindi/Gujarati glyph shaping. "
            "Install pango1.0-tools and fonts-noto-core/fonts-noto-extra."
        )

    markup_file = out_path.with_suffix(".pango")
    markup_file.write_text(markup_text, encoding="utf-8")

    cmd = [
        "pango-view",
        "--no-display",
        "--background=transparent",
        "--dpi=96",
        "--markup",
        f"--font={font_desc}",
        f"--width={width_px}",
        "--align=center",
        "--margin=10",
        "--output",
        str(out_path),
        str(markup_file),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"pango-view failed: {result.stderr.strip()}")
    return out_path


def _render_text_layers(content: ShortContent, work_dir: Path) -> dict[str, Path]:
    """Render header, Hindi, Gujarati, English, and footer text layers to transparent PNGs."""
    text_width = 860

    header_markup = (
        '<span foreground="#FFD97D" weight="bold" size="26000">'
        "श्री हित प्रेमानंद जी महाराज\n"
        "</span>"
        '<span foreground="#F5E6C8" size="18000">'
        "શ્રી પ્રેમાનંદ જી મહારાજ  •  Vrindavan"
        "</span>"
    )
    hindi_markup = (
        f'<span foreground="#FFFFFF" weight="bold" line_height="1.24" size="36000">'
        f"{html.escape(content.hindi_quote)}"
        f"</span>"
    )
    gujarati_markup = (
        f'<span foreground="#FFE7A8" weight="semibold" line_height="1.24" size="33000">'
        f"{html.escape(content.gujarati_quote)}"
        f"</span>"
    )
    english_markup = (
        f'<span foreground="#E6ECF5" style="italic" line_height="1.24" size="26000">'
        f"{html.escape(content.english_quote)}"
        f"</span>"
    )
    footer_markup = (
        '<span foreground="#FFD97D" weight="bold" size="21000">'
        "॥ राधे राधे ॥  •  રાધે રાધે"
        "</span>"
    )

    specs = [
        ("header", header_markup, "Noto Sans Devanagari, Noto Sans Gujarati, Noto Sans 24", 880),
        ("hindi", hindi_markup, "Noto Sans Devanagari 28", text_width),
        ("gujarati", gujarati_markup, "Noto Sans Gujarati 26", text_width),
        ("english", english_markup, "Noto Sans 22", text_width),
        ("footer", footer_markup, "Noto Sans Devanagari, Noto Sans Gujarati 20", 860),
    ]

    paths: dict[str, Path] = {}
    for name, markup, font_desc, width_px in specs:
        out_png = work_dir / f"layer_{name}.png"
        paths[name] = _render_pango_text(markup, out_png, font_desc, width_px)
    return paths


def render_short_video(
    settings: Settings,
    content: ShortContent,
    background_path: Path,
    audio_path: Path,
    work_dir: Path,
    output_video: Path,
) -> Path:
    """Compose the animated 1080x1920 18-second Short using FFmpeg."""
    card_path = _create_card_overlay(
        settings.video_width,
        settings.video_height,
        work_dir / "card_overlay.png",
    )
    layers = _render_text_layers(content, work_dir)

    dur = settings.video_duration
    fps = settings.video_fps
    total_frames = dur * fps

    # Center text blocks inside their dedicated sections on the 1080x1920 card
    filter_complex = (
        f"[0:v]scale=2160:3840,"
        f"zoompan=z='min(zoom+0.00045,1.08)':"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={total_frames}:s={settings.video_width}x{settings.video_height}:fps={fps}[bg];"
        "[bg][1:v]overlay=0:0:shortest=1[with_card];"
        "[2:v]format=rgba,fade=t=in:st=0.2:d=0.6:alpha=1[hdr];"
        "[3:v]format=rgba,fade=t=in:st=0.6:d=0.8:alpha=1[hin];"
        "[4:v]format=rgba,fade=t=in:st=4.0:d=0.8:alpha=1[guj];"
        "[5:v]format=rgba,fade=t=in:st=7.5:d=0.8:alpha=1[eng];"
        "[6:v]format=rgba,fade=t=in:st=0.4:d=0.6:alpha=1[ftr];"
        "[with_card][hdr]overlay=(W-w)/2:270:shortest=1[v1];"
        "[v1][hin]overlay=(W-w)/2:445+(350-h)/2:shortest=1[v2];"
        "[v2][guj]overlay=(W-w)/2:850+(350-h)/2:shortest=1[v3];"
        "[v3][eng]overlay=(W-w)/2:1255+(290-h)/2:shortest=1[v4];"
        "[v4][ftr]overlay=(W-w)/2:1575:shortest=1[vout]"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(background_path),
        "-loop",
        "1",
        "-t",
        str(dur),
        "-i",
        str(card_path),
        "-loop",
        "1",
        "-t",
        str(dur),
        "-i",
        str(layers["header"]),
        "-loop",
        "1",
        "-t",
        str(dur),
        "-i",
        str(layers["hindi"]),
        "-loop",
        "1",
        "-t",
        str(dur),
        "-i",
        str(layers["gujarati"]),
        "-loop",
        "1",
        "-t",
        str(dur),
        "-i",
        str(layers["english"]),
        "-loop",
        "1",
        "-t",
        str(dur),
        "-i",
        str(layers["footer"]),
        "-i",
        str(audio_path),
        "-filter_complex",
        filter_complex,
        "-map",
        "[vout]",
        "-map",
        "7:a",
        "-t",
        str(dur),
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-movflags",
        "+faststart",
        str(output_video),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg video render failed: {result.stderr.strip()}")
    return output_video
