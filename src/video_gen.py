"""Render 1080x1920 single-language (Hindi OR English) devotional Shorts with strict margins."""

from __future__ import annotations

import html
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

from src.config import Settings
from src.content_gen import ShortContent

CARD_LEFT = 72
CARD_RIGHT = 1008
CARD_TOP = 190
CARD_BOTTOM = 1100
INNER_PADDING_X = 68
MAX_TEXT_WIDTH = (CARD_RIGHT - CARD_LEFT) - (2 * INNER_PADDING_X)  # 800 px strictly inside card


def _create_card_overlay(width: int, height: int, out_path: Path) -> Path:
    """Create a sleek translucent devotional card in the upper-middle so lower art stays visible."""
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Soft top scrim for clean framing
    for y in range(210):
        alpha = int(115 * (1 - y / 210))
        draw.line([(0, y), (width, y)], fill=(10, 6, 20, alpha))

    card_box = [CARD_LEFT, CARD_TOP, CARD_RIGHT, CARD_BOTTOM]
    draw.rounded_rectangle(card_box, radius=40, fill=(12, 8, 22, 184))
    draw.rounded_rectangle(card_box, radius=40, outline=(245, 196, 92, 210), width=4)

    inner_box = [CARD_LEFT + 14, CARD_TOP + 14, CARD_RIGHT - 14, CARD_BOTTOM - 14]
    draw.rounded_rectangle(inner_box, radius=30, outline=(245, 196, 92, 75), width=2)

    # Golden dividers separating Header | Quote | Spiritual Message | Footer
    for div_y in (350, 745, 975):
        draw.line(
            [(width // 2 - 220, div_y), (width // 2 + 220, div_y)],
            fill=(245, 196, 92, 145),
            width=2,
        )

    overlay.save(out_path, format="PNG")
    return out_path


def _fit_layer_to_box(png_path: Path, max_w: int, max_h: int) -> Path:
    """Trim transparent margins and proportionally clamp PNG within (max_w, max_h)."""
    with Image.open(png_path) as img:
        rgba = img.convert("RGBA")
        bbox = rgba.getbbox()
        if bbox:
            rgba = rgba.crop(bbox)
        if rgba.width > max_w or rgba.height > max_h:
            rgba.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
        rgba.save(png_path, format="PNG")
    return png_path


def _render_pango_text(
    markup_text: str,
    out_path: Path,
    font_desc: str,
    wrap_width_px: int,
    max_w: int,
    max_h: int,
) -> Path:
    """Render Pango markup at 72 DPI (1pt=1px) and clamp strictly inside card bounds."""
    if not shutil.which("pango-view"):
        raise RuntimeError(
            "pango-view is required for proper Hindi glyph shaping. "
            "Install pango1.0-tools and fonts-noto-core/fonts-noto-extra."
        )

    markup_file = out_path.with_suffix(".pango")
    markup_file.write_text(markup_text, encoding="utf-8")

    cmd = [
        "pango-view",
        "--no-display",
        "--background=transparent",
        "--dpi=72",
        "--markup",
        f"--font={font_desc}",
        f"--width={wrap_width_px}",
        "--align=center",
        "--margin=8",
        "--output",
        str(out_path),
        str(markup_file),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"pango-view failed: {result.stderr.strip()}")

    return _fit_layer_to_box(out_path, max_w, max_h)


def _render_text_layers(content: ShortContent, work_dir: Path) -> dict[str, Path]:
    """Render single-language (Hindi OR English) layers strictly within inner card margins."""
    is_hindi = content.language == "hindi"

    if is_hindi:
        header_markup = (
            '<span foreground="#FFD97D" weight="bold" size="38000">'
            "॥ श्री हित प्रेमानंद जी महाराज ॥"
            "</span>"
        )
        quote_markup = (
            f'<span foreground="#FFFFFF" weight="bold" line_height="1.26" size="46000">'
            f"{html.escape(content.quote_text)}"
            f"</span>"
        )
        message_markup = (
            f'<span foreground="#FFE7A8" weight="semibold" line_height="1.24" size="34000">'
            f"{html.escape(content.message_text)}"
            f"</span>"
        )
        footer_markup = (
            '<span foreground="#FFD97D" weight="bold" size="30000">'
            "॥ राधे राधे ॥  •  वृन्दावन"
            "</span>"
        )
        quote_font = "Noto Sans Devanagari 44"
        msg_font = "Noto Sans Devanagari 32"
        hdr_font = "Noto Sans Devanagari 36"
    else:
        header_markup = (
            '<span foreground="#FFD97D" weight="bold" size="36000">'
            "Shri Hit Premanand Ji Maharaj"
            "</span>"
        )
        quote_markup = (
            f'<span foreground="#FFFFFF" weight="bold" line_height="1.26" size="44000">'
            f"{html.escape(content.quote_text)}"
            f"</span>"
        )
        message_markup = (
            f'<span foreground="#FFE7A8" style="italic" line_height="1.24" size="32000">'
            f"{html.escape(content.message_text)}"
            f"</span>"
        )
        footer_markup = (
            '<span foreground="#FFD97D" weight="bold" size="28000">'
            "Radhe Radhe  •  Vrindavan"
            "</span>"
        )
        quote_font = "Noto Sans 42"
        msg_font = "Noto Sans 30"
        hdr_font = "Noto Sans 34"

    specs = [
        ("header", header_markup, hdr_font, MAX_TEXT_WIDTH, MAX_TEXT_WIDTH, 110),
        ("quote", quote_markup, quote_font, MAX_TEXT_WIDTH - 20, MAX_TEXT_WIDTH - 20, 340),
        ("message", message_markup, msg_font, MAX_TEXT_WIDTH - 20, MAX_TEXT_WIDTH - 20, 185),
        ("footer", footer_markup, hdr_font, MAX_TEXT_WIDTH, MAX_TEXT_WIDTH, 75),
    ]

    paths: dict[str, Path] = {}
    for name, markup, font_desc, wrap_w, max_w, max_h in specs:
        out_png = work_dir / f"layer_{name}.png"
        paths[name] = _render_pango_text(markup, out_png, font_desc, wrap_w, max_w, max_h)
    return paths


def render_short_video(
    settings: Settings,
    content: ShortContent,
    background_path: Path,
    audio_path: Path,
    work_dir: Path,
    output_video: Path,
) -> Path:
    """Compose the animated 1080x1920 Short with centered margin-safe text and Krishna art."""
    card_path = _create_card_overlay(
        settings.video_width,
        settings.video_height,
        work_dir / "card_overlay.png",
    )
    layers = _render_text_layers(content, work_dir)

    dur = settings.video_duration
    fps = settings.video_fps
    total_frames = dur * fps

    # Card slots:
    # Header:  y = 215..335 (height 120)
    # Quote:   y = 375..730 (height 355)
    # Message: y = 765..960 (height 195)
    # Footer:  y = 995..1075 (height 80)
    filter_complex = (
        f"[0:v]scale=2160:3840,"
        f"zoompan=z='min(zoom+0.0004,1.07)':"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={total_frames}:s={settings.video_width}x{settings.video_height}:fps={fps}[bg];"
        "[bg][1:v]overlay=0:0:shortest=1[with_card];"
        "[2:v]format=rgba,fade=t=in:st=0.2:d=0.6:alpha=1[hdr];"
        "[3:v]format=rgba,fade=t=in:st=0.6:d=0.8:alpha=1[quo];"
        "[4:v]format=rgba,fade=t=in:st=3.2:d=0.8:alpha=1[msg];"
        "[5:v]format=rgba,fade=t=in:st=0.4:d=0.6:alpha=1[ftr];"
        "[with_card][hdr]overlay=(W-w)/2:215+(120-h)/2:shortest=1[v1];"
        "[v1][quo]overlay=(W-w)/2:375+(355-h)/2:shortest=1[v2];"
        "[v2][msg]overlay=(W-w)/2:765+(195-h)/2:shortest=1[v3];"
        "[v3][ftr]overlay=(W-w)/2:995+(80-h)/2:shortest=1[vout]"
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
        str(layers["quote"]),
        "-loop",
        "1",
        "-t",
        str(dur),
        "-i",
        str(layers["message"]),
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
        "6:a",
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
