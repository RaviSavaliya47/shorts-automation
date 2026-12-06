"""Zero-cost trending topic and hashtag researcher for Premanand Maharaj Shorts."""

from __future__ import annotations

import json
import random
import xml.etree.ElementTree as ET
from dataclasses import dataclass

import requests

YOUTUBE_SUGGEST_URL = "https://suggestqueries.google.com/complete/search"
GOOGLE_TRENDS_RSS_IN = "https://trends.google.com/trending/rss?geo=IN"

SEED_QUERIES = [
    "premanand maharaj status",
    "premanand ji maharaj",
    "radha naam status",
    "premanand maharaj gujarati status",
    "premanand maharaj motivational",
]

CORE_SPIRITUAL_TOPICS = [
    "Power of Radha Naam Jap in Kaliyug",
    "How to stay calm when people hurt you",
    "Overcoming anxiety and overthinking through Bhakti",
    "Why true surrender brings fearless peace",
    "Controlling anger and ego in daily life",
    "Morning gratitude and remembering Krishna",
    "Patience during hard times and divine timing",
    "Purity of heart, truth, and selfless Seva",
    "How to focus mind during Naam Jap",
    "Letting go of past regrets with God's grace",
    "Finding joy in simplicity and Satsang",
    "Protecting peace of mind from negative company",
]


@dataclass
class ResearchResult:
    """Trending keywords and chosen spiritual theme for the current run."""

    topic: str
    trending_keywords: list[str]
    suggested_hashtags: list[str]


def _fetch_youtube_autocomplete(query: str) -> list[str]:
    """Fetch live YouTube search autocomplete suggestions (free, no API key)."""
    try:
        resp = requests.get(
            YOUTUBE_SUGGEST_URL,
            params={"client": "firefox", "ds": "yt", "q": query},
            timeout=8,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        resp.raise_for_status()
        payload = resp.json()
        if isinstance(payload, list) and len(payload) > 1 and isinstance(payload[1], list):
            return [str(item).strip() for item in payload[1] if str(item).strip()]
    except (requests.RequestException, ValueError):
        pass
    return []


def _fetch_google_trends_india() -> list[str]:
    """Fetch current India trending search terms via Google Trends RSS (free)."""
    try:
        resp = requests.get(GOOGLE_TRENDS_RSS_IN, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
        root = ET.fromstring(resp.text)
        titles = [
            el.text.strip()
            for el in root.findall(".//item/title")
            if el.text and el.text.strip()
        ]
        return titles[:10]
    except (requests.RequestException, ET.ParseError):
        return []


def _to_hashtags(keywords: list[str]) -> list[str]:
    """Convert short phrases into clean CamelCase YouTube hashtags."""
    base = [
        "#PremanandMaharaj",
        "#PremanandJiMaharaj",
        "#RadhaNaam",
        "#BhaktiStatus",
        "#GujaratiStatus",
        "#HindiQuotes",
        "#Vrindavan",
        "#RadheRadhe",
        "#SpiritualShorts",
        "#Shorts",
    ]
    seen = {tag.lower() for tag in base}
    extras: list[str] = []
    for kw in keywords[:6]:
        words = [w for w in kw.split() if w.isalnum()]
        if 1 <= len(words) <= 4:
            tag = "#" + "".join(w.capitalize() for w in words)
            if tag.lower() not in seen and len(tag) <= 28:
                seen.add(tag.lower())
                extras.append(tag)
    return (base[:6] + extras + base[6:])[:12]


def research_trending_topic(used_topics: list[str]) -> ResearchResult:
    """Pick an unused devotional topic enriched with live YouTube search trends."""
    keywords: list[str] = []
    for query in random.sample(SEED_QUERIES, k=min(3, len(SEED_QUERIES))):
        keywords.extend(_fetch_youtube_autocomplete(query))

    # Deduplicate preserving order
    unique_keywords = list(dict.fromkeys(keywords))
    india_trends = _fetch_google_trends_india()
    if india_trends:
        # Keep India trends only as subtle context keywords, not off-topic spam
        unique_keywords.extend(india_trends[:3])

    used_lower = {t.lower() for t in used_topics}
    candidates = [t for t in CORE_SPIRITUAL_TOPICS if t.lower() not in used_lower]
    if not candidates:
        candidates = CORE_SPIRITUAL_TOPICS

    topic = random.choice(candidates)
    hashtags = _to_hashtags(unique_keywords)
    return ResearchResult(
        topic=topic,
        trending_keywords=unique_keywords[:12],
        suggested_hashtags=hashtags,
    )
