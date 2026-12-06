"""Fetch or generate vertical 1080x1920 devotional background images."""

from __future__ import annotations

import math
import random
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from src.config import BACKGROUNDS_DIR, Settings

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def _prepare_portrait_image(source_path: Path, dest_path: Path, width: int, height: int) -> Path:
    """Center-crop and darken an image slightly for crisp devotional text contrast."""
    with Image.open(source_path) as img:
        rgb = img.convert("RGB")
        src_w, src_h = rgb.size
        target_ratio = width / height
        src_ratio = src_w / src_h

        if src_ratio > target_ratio:
            new_w = int(src_h * target_ratio)
            left = (src_w - new_w) // 2
            rgb = rgb.crop((left, 0, left + new_w, src_h))
        else:
            new_h = int(src_w / target_ratio)
            top = (src_h - new_h) // 2
            rgb = rgb.crop((0, top, src_w, top + new_h))

        rgb = rgb.resize((width, height), Image.Resampling.LANCZOS)
        rgb = ImageEnhance.Brightness(rgb).enhance(0.68)
        rgb = ImageEnhance.Color(rgb).enhance(1.12)
        rgb.save(dest_path, format="JPEG", quality=92)
    return dest_path


def _fetch_pexels(query: str, api_key: str, raw_path: Path) -> bool:
    """Download a random vertical photo from Pexels."""
    try:
        resp = requests.get(
            "https://api.pexels.com/v1/search",
            headers={"Authorization": api_key},
            params={"query": query, "orientation": "portrait", "per_page": 15, "size": "large"},
            timeout=12,
        )
        resp.raise_for_status()
        photos = resp.json().get("photos", [])
        if not photos:
            return False
        chosen = random.choice(photos)
        img_url = chosen["src"].get("large2x") or chosen["src"].get("portrait") or chosen["src"]["original"]
        img_resp = requests.get(img_url, timeout=20)
        img_resp.raise_for_status()
        raw_path.write_bytes(img_resp.content)
        return True
    except (requests.RequestException, KeyError, ValueError) as exc:
        print(f"[media] Pexels fetch skipped: {exc}")
        return False


def _fetch_pixabay(query: str, api_key: str, raw_path: Path) -> bool:
    """Download a random vertical photo from Pixabay."""
    try:
        resp = requests.get(
            "https://pixabay.com/api/",
            params={
                "key": api_key,
                "q": query,
                "image_type": "photo",
                "orientation": "vertical",
                "safesearch": "true",
                "per_page": 15,
            },
            timeout=12,
        )
        resp.raise_for_status()
        hits = resp.json().get("hits", [])
        if not hits:
            return False
        chosen = random.choice(hits)
        img_url = chosen.get("largeImageURL") or chosen.get("webformatURL")
        if not img_url:
            return False
        img_resp = requests.get(img_url, timeout=20)
        img_resp.raise_for_status()
        raw_path.write_bytes(img_resp.content)
        return True
    except (requests.RequestException, ValueError) as exc:
        print(f"[media] Pixabay fetch skipped: {exc}")
        return False


def _generate_devotional_gradient(dest_path: Path, width: int, height: int) -> Path:
    """Create a serene warm saffron-indigo mandala gradient if no stock image is available."""
    palettes = [
        ((24, 14, 46), (118, 48, 22), (242, 169, 59)),
        ((15, 28, 52), (82, 34, 62), (235, 160, 72)),
        ((32, 18, 12), (120, 58, 18), (245, 186, 82)),
    ]
    top_c, mid_c, glow_c = random.choice(palettes)

    img = Image.new("RGB", (width, height), top_c)
    draw = ImageDraw.Draw(img)

    for y in range(height):
        t = y / max(1, height - 1)
        r = int(top_c[0] * (1 - t) + mid_c[0] * t)
        g = int(top_c[1] * (1 - t) + mid_c[1] * t)
        b = int(top_c[2] * (1 - t) + mid_c[2] * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    cx, cy = width // 2, int(height * 0.34)
    for radius, alpha in [(520, 22), (380, 32), (250, 48), (140, 68)]:
        gdraw.ellipse(
            [cx - radius, cy - radius, cx + radius, cy + radius],
            fill=(glow_c[0], glow_c[1], glow_c[2], alpha),
        )

    # Subtle sacred geometry petals around the central glow
    for angle_deg in range(0, 360, 30):
        rad = math.radians(angle_deg)
        px = cx + int(math.cos(rad) * 290)
        py = cy + int(math.sin(rad) * 290)
        gdraw.ellipse([px - 55, py - 55, px + 55, py + 55], outline=(255, 220, 145, 35), width=2)

    glow = glow.filter(ImageFilter.GaussianBlur(radius=18))
    combined = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    combined.save(dest_path, format="JPEG", quality=92)
    return dest_path


def acquire_background_image(settings: Settings, query: str, work_dir: Path) -> Path:
    """Get a portrait devotional background image from APIs, local assets, or procedural art."""
    raw_path = work_dir / "bg_raw.jpg"
    final_path = work_dir / "bg_portrait.jpg"

    if settings.pexels_api_key and _fetch_pexels(query, settings.pexels_api_key, raw_path):
        print("[media] Using Pexels vertical background.")
        return _prepare_portrait_image(raw_path, final_path, settings.video_width, settings.video_height)

    if settings.pixabay_api_key and _fetch_pixabay(query, settings.pixabay_api_key, raw_path):
        print("[media] Using Pixabay vertical background.")
        return _prepare_portrait_image(raw_path, final_path, settings.video_width, settings.video_height)

    local_images = [
        p for p in BACKGROUNDS_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    ]
    if local_images:
        chosen = random.choice(local_images)
        print(f"[media] Using local background: {chosen.name}")
        return _prepare_portrait_image(chosen, final_path, settings.video_width, settings.video_height)

    print("[media] Generating devotional gradient background.")
    return _generate_devotional_gradient(final_path, settings.video_width, settings.video_height)
