"""Select or fetch vertical 1080x1920 Krishna & Vrindavan devotional backgrounds."""

from __future__ import annotations

import random
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageEnhance

from src.config import BACKGROUNDS_DIR, Settings

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def _prepare_portrait_image(source_path: Path, dest_path: Path, width: int, height: int) -> Path:
    """Center-crop to 9:16 portrait while keeping devotional artwork vibrant."""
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
        rgb = ImageEnhance.Brightness(rgb).enhance(0.88)
        rgb = ImageEnhance.Color(rgb).enhance(1.08)
        rgb.save(dest_path, format="JPEG", quality=93)
    return dest_path


def _fetch_pexels(query: str, api_key: str, raw_path: Path) -> bool:
    """Download a vertical devotional photo from Pexels."""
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
    """Download a vertical devotional photo from Pixabay."""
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


def _generate_fallback_gradient(dest_path: Path, width: int, height: int) -> Path:
    """Generate a fallback saffron-indigo devotional gradient if no images exist."""
    img = Image.new("RGB", (width, height), (24, 14, 46))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / max(1, height - 1)
        r = int(24 * (1 - t) + 118 * t)
        g = int(14 * (1 - t) + 48 * t)
        b = int(46 * (1 - t) + 22 * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b))
    img.save(dest_path, format="JPEG", quality=92)
    return dest_path


def acquire_background_image(
    settings: Settings,
    query: str,
    work_dir: Path,
    last_background: str | None = None,
) -> tuple[Path, str]:
    """Select copyright-free Krishna/Vrindavan art first, or stock APIs if requested."""
    raw_path = work_dir / "bg_raw.jpg"
    final_path = work_dir / "bg_portrait.jpg"

    local_images = sorted(
        p for p in BACKGROUNDS_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    )

    if settings.prefer_stock_api:
        if settings.pexels_api_key and _fetch_pexels(query, settings.pexels_api_key, raw_path):
            print("[media] Using Pexels vertical background.")
            return _prepare_portrait_image(raw_path, final_path, settings.video_width, settings.video_height), "pexels"
        if settings.pixabay_api_key and _fetch_pixabay(query, settings.pixabay_api_key, raw_path):
            print("[media] Using Pixabay vertical background.")
            return _prepare_portrait_image(raw_path, final_path, settings.video_width, settings.video_height), "pixabay"

    if local_images:
        candidates = [p for p in local_images if p.name != last_background] or local_images
        chosen = random.choice(candidates)
        print(f"[media] Using local devotional background: {chosen.name}")
        return (
            _prepare_portrait_image(chosen, final_path, settings.video_width, settings.video_height),
            chosen.name,
        )

    if settings.pexels_api_key and _fetch_pexels(query, settings.pexels_api_key, raw_path):
        print("[media] Using Pexels vertical background.")
        return _prepare_portrait_image(raw_path, final_path, settings.video_width, settings.video_height), "pexels"

    if settings.pixabay_api_key and _fetch_pixabay(query, settings.pixabay_api_key, raw_path):
        print("[media] Using Pixabay vertical background.")
        return _prepare_portrait_image(raw_path, final_path, settings.video_width, settings.video_height), "pixabay"

    print("[media] Using fallback devotional gradient.")
    return _generate_fallback_gradient(final_path, settings.video_width, settings.video_height), "gradient"
