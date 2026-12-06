"""Upload generated YouTube Shorts via YouTube Data API v3 using OAuth refresh token."""

from __future__ import annotations

from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from src.config import Settings
from src.content_gen import ShortContent

YOUTUBE_UPLOAD_SCOPE = "https://www.googleapis.com/auth/youtube.upload"
TOKEN_URI = "https://oauth2.googleapis.com/token"
VALID_PRIVACY = {"public", "private", "unlisted"}


def _build_credentials(settings: Settings) -> Credentials:
    """Create and refresh OAuth2 credentials from stored secrets."""
    if not (settings.youtube_client_id and settings.youtube_client_secret and settings.youtube_refresh_token):
        raise RuntimeError(
            "Missing YouTube OAuth credentials. Set YOUTUBE_CLIENT_ID, "
            "YOUTUBE_CLIENT_SECRET, and YOUTUBE_REFRESH_TOKEN."
        )
    creds = Credentials(
        token=None,
        refresh_token=settings.youtube_refresh_token,
        token_uri=TOKEN_URI,
        client_id=settings.youtube_client_id,
        client_secret=settings.youtube_client_secret,
        scopes=[YOUTUBE_UPLOAD_SCOPE],
    )
    creds.refresh(Request())
    return creds


def upload_short(settings: Settings, video_path: Path, content: ShortContent) -> str:
    """Upload MP4 Short to YouTube and return the resulting video ID."""
    privacy = settings.youtube_privacy_status if settings.youtube_privacy_status in VALID_PRIVACY else "public"
    creds = _build_credentials(settings)
    youtube = build("youtube", "v3", credentials=creds)

    tags = [tag.lstrip("#") for tag in content.hashtags if tag.lstrip("#")]
    body = {
        "snippet": {
            "title": content.title[:100],
            "description": content.description[:5000],
            "tags": tags[:15],
            "categoryId": settings.youtube_category_id,
            "defaultLanguage": "hi" if content.language == "hindi" else "en",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(
        str(video_path),
        mimetype="video/mp4",
        chunksize=4 * 1024 * 1024,
        resumable=True,
    )
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"[youtube] Upload progress: {int(status.progress() * 100)}%")

    video_id = response["id"]
    print(f"[youtube] Uploaded successfully: https://youtube.com/shorts/{video_id}")
    return video_id
