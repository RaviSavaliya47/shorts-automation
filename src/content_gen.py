"""Generate single-language (Hindi OR English) devotional Shorts content and SEO metadata."""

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
    """All text and metadata needed to render and upload a single-language YouTube Short."""

    language: str  # "hindi" or "english"
    topic: str
    quote_text: str
    message_text: str
    title: str
    description: str
    hashtags: list[str]
    image_query: str


PROMPT_TEMPLATE = """You are a devotional content writer creating a 15-20 second YouTube Short inspired by Shri Hit Premanand Govind Sharan Ji Maharaj (Vrindavan).

Target On-Screen Language: {language_upper} ONLY
Topic: {topic}
Trending YouTube keywords for SEO alignment: {keywords}
Suggested hashtags: {hashtags}

Return ONLY valid JSON with these exact keys:
{{
  "topic": "{topic}",
  "quote_text": "A 2-line devotional quote in {language_upper} ONLY (max 95 characters total, use \\n for a clean line break). Do NOT mix Hindi and English inside quote_text.",
  "message_text": "A short 1-line spiritual takeaway/message in {language_upper} ONLY (max 75 characters). Do NOT mix languages.",
  "title": "Engaging YouTube Shorts title with 1 emoji and #shorts at the end (max 92 characters). Include Premanand Maharaj / Krishna appeal.",
  "description": "Short devotional description including Hindi, Gujarati, and English lines plus relevant hashtags for wider reach.",
  "hashtags": ["#PremanandMaharaj", "#RadhaNaam", "... (8 to 10 hashtags covering Hindi, Gujarati, English bhakti tags)"],
  "image_query": "3-5 English keywords for a peaceful vertical Krishna/Vrindavan devotional image"
}}

Strict Rules:
- quote_text and message_text MUST be strictly in {language_upper} only (if HINDI, write only Devanagari Hindi; if ENGLISH, write only English).
- Keep quote_text and message_text concise so they display with generous margins on a 1080x1920 vertical Shorts card.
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


def _load_fallback(language: str, used_hashes: list[str]) -> ShortContent:
    """Pick an unused curated single-language quote from local fallback storage."""
    items = json.loads(FALLBACK_QUOTES_FILE.read_text(encoding="utf-8"))
    quote_key = "hindi_quote" if language == "hindi" else "english_quote"
    msg_key = "hindi_message" if language == "hindi" else "english_message"

    unused = [item for item in items if quote_hash(item[quote_key]) not in used_hashes]
    chosen = random.choice(unused or items)

    title = chosen["title"]
    if language == "english":
        title = f"{chosen['topic']} 🙏 | Premanand Maharaj Quote #shorts"

    return ShortContent(
        language=language,
        topic=chosen["topic"],
        quote_text=chosen[quote_key],
        message_text=chosen[msg_key],
        title=title[:95],
        description=chosen["description"],
        hashtags=chosen["hashtags"],
        image_query=chosen.get("image_query", "krishna flute vrindavan devotional"),
    )


def generate_short_content(
    settings: Settings,
    research: ResearchResult,
    language: str,
    used_hashes: list[str],
) -> ShortContent:
    """Generate single-language quote & spiritual message via Gemini, falling back safely."""
    if not settings.gemini_api_key:
        print(f"[content_gen] GEMINI_API_KEY not set; using curated {language} fallback quote.")
        return _load_fallback(language, used_hashes)

    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = PROMPT_TEMPLATE.format(
        language_upper=language.upper(),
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
            quote_text = str(data["quote_text"]).strip()
            message_text = str(data["message_text"]).strip()
            if not (quote_text and message_text):
                raise ValueError("Missing quote_text or message_text.")
            if quote_hash(quote_text) in used_hashes and attempt == 0:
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
                language=language,
                topic=str(data.get("topic", research.topic)).strip(),
                quote_text=quote_text,
                message_text=message_text,
                title=title,
                description=description,
                hashtags=hashtags,
                image_query=str(data.get("image_query", "krishna flute vrindavan")).strip(),
            )
        except Exception as exc:
            print(f"[content_gen] Gemini attempt {attempt + 1} failed: {exc}")

    print(f"[content_gen] Falling back to curated {language} quote bank.")
    return _load_fallback(language, used_hashes)
