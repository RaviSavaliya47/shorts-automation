"""Generate trilingual (Hindi, Gujarati, English) devotional Shorts content."""

from __future__ import annotations

import json
import random
import re
from dataclasses import dataclass

from google import genai
from google.genai import types

from src.config import FALLBACK_QUOTES_FILE, Settings
from src.history import quote_hash
from src.research import ResearchResult


@dataclass
class ShortContent:
    """All text and metadata needed to render and upload a YouTube Short."""

    topic: str
    hindi_quote: str
    gujarati_quote: str
    english_quote: str
    title: str
    description: str
    hashtags: list[str]
    image_query: str


PROMPT_TEMPLATE = """You are a devotional content writer creating a 15-20 second YouTube Short inspired by Shri Hit Premanand Govind Sharan Ji Maharaj (Vrindavan).

Topic: {topic}
Trending YouTube keywords to subtly align title/tags with: {keywords}
Suggested hashtags: {hashtags}

Return ONLY valid JSON with these exact keys:
{{
  "topic": "{topic}",
  "hindi_quote": "2 short impactful lines in Hindi Devanagari (max 110 characters total, use \\n between lines). Authentic, humble, peaceful bhakti tone.",
  "gujarati_quote": "Accurate, natural translation of the same message in Gujarati script (2 short lines, max 115 characters total, use \\n between lines).",
  "english_quote": "Crisp, heartfelt English translation (1-2 short lines, max 115 characters total).",
  "title": "Engaging YouTube Shorts title mixing Hindi/Gujarati/English appeal with 1 emoji and #shorts at the end (max 92 characters).",
  "description": "Short devotional description with Hindi, Gujarati, and English lines plus relevant hashtags.",
  "hashtags": ["#PremanandMaharaj", "#RadhaNaam", "... (8 to 10 hashtags covering Hindi, Gujarati, English bhakti tags)"],
  "image_query": "3-5 English keywords for a peaceful vertical devotional stock photo (e.g. 'indian temple diya lamp sunrise', 'lotus flower river morning glow')"
}}

Rules:
- Keep quotes concise so all three languages fit comfortably on a 1080x1920 Shorts card and are readable in 18 seconds.
- Do not fabricate specific historical dates or controversial claims. Focus on universal Premanand Maharaj teachings: Radha Naam, surrender, humility, calmness, purity, love for God.
- Return raw JSON only (no markdown fences).
"""


def _extract_json(raw_text: str) -> dict:
    """Parse JSON from Gemini output, stripping optional code fences."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    return json.loads(cleaned)


def _normalize_hashtags(tags: list[str], fallback_tags: list[str]) -> list[str]:
    """Ensure every hashtag starts with # and #Shorts is included."""
    cleaned: list[str] = []
    seen: set[str] = set()
    for tag in tags + fallback_tags:
        t = str(tag).strip().replace(" ", "")
        if not t:
            continue
        if not t.startswith("#"):
            t = f"#{t}"
        if t.lower() not in seen:
            seen.add(t.lower())
            cleaned.append(t)
    if "#shorts" not in seen:
        cleaned.append("#Shorts")
    return cleaned[:12]


def _load_fallback(used_hashes: list[str]) -> ShortContent:
    """Pick an unused curated quote from local fallback storage."""
    items = json.loads(FALLBACK_QUOTES_FILE.read_text(encoding="utf-8"))
    unused = [item for item in items if quote_hash(item["hindi_quote"]) not in used_hashes]
    chosen = random.choice(unused or items)
    return ShortContent(
        topic=chosen["topic"],
        hindi_quote=chosen["hindi_quote"],
        gujarati_quote=chosen["gujarati_quote"],
        english_quote=chosen["english_quote"],
        title=chosen["title"][:95],
        description=chosen["description"],
        hashtags=chosen["hashtags"],
        image_query=chosen.get("image_query", "spiritual sunrise temple peaceful"),
    )


def generate_short_content(
    settings: Settings,
    research: ResearchResult,
    used_hashes: list[str],
) -> ShortContent:
    """Generate trilingual quote & SEO metadata via Gemini, falling back safely."""
    if not settings.gemini_api_key:
        print("[content_gen] GEMINI_API_KEY not set; using curated fallback quote.")
        return _load_fallback(used_hashes)

    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = PROMPT_TEMPLATE.format(
        topic=research.topic,
        keywords=", ".join(research.trending_keywords) or "Premanand Maharaj status",
        hashtags=" ".join(research.suggested_hashtags),
    )

    for attempt in range(2):
        try:
            response = client.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.85,
                    response_mime_type="application/json",
                ),
            )
            data = _extract_json(response.text or "")
            hindi_q = str(data["hindi_quote"]).strip()
            guj_q = str(data["gujarati_quote"]).strip()
            eng_q = str(data["english_quote"]).strip()
            if not (hindi_q and guj_q and eng_q):
                raise ValueError("Missing one of the required language quotes.")
            if quote_hash(hindi_q) in used_hashes and attempt == 0:
                prompt += "\nGenerate a completely different quote wording from previous runs."
                continue

            hashtags = _normalize_hashtags(
                list(data.get("hashtags", [])),
                research.suggested_hashtags,
            )
            title = str(data["title"]).strip()[:95]
            if "#short" not in title.lower():
                title = f"{title[:86].rstrip()} #shorts"
            description = str(data["description"]).strip()
            tag_line = " ".join(hashtags)
            if tag_line not in description:
                description = f"{description}\n\n{tag_line}"

            return ShortContent(
                topic=str(data.get("topic", research.topic)).strip(),
                hindi_quote=hindi_q,
                gujarati_quote=guj_q,
                english_quote=eng_q,
                title=title,
                description=description,
                hashtags=hashtags,
                image_query=str(data.get("image_query", "peaceful sunrise temple")).strip(),
            )
        except Exception as exc:
            print(f"[content_gen] Gemini attempt {attempt + 1} failed: {exc}")

    print("[content_gen] Falling back to curated quote bank.")
    return _load_fallback(used_hashes)
