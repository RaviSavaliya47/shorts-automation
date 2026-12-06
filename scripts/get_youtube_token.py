"""One-time helper to generate a YouTube OAuth2 Refresh Token for GitHub Secrets."""

from __future__ import annotations

import json
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def main() -> None:
    """Run local OAuth flow using client_secret.json or pasted Client ID/Secret."""
    secret_file = Path("client_secret.json")

    if secret_file.exists():
        flow = InstalledAppFlow.from_client_secrets_file(str(secret_file), SCOPES)
    else:
        print("client_secret.json not found in current folder.")
        client_id = input("Paste your Google OAuth Client ID: ").strip()
        client_secret = input("Paste your Google OAuth Client Secret: ").strip()
        client_config = {
            "installed": {
                "client_id": client_id,
                "client_secret": client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": ["http://localhost"],
            }
        }
        flow = InstalledAppFlow.from_client_config(client_config, SCOPES)

    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    print("\n=== Copy these 3 values into your GitHub Repository Secrets ===")
    print(f"YOUTUBE_CLIENT_ID     = {creds.client_id}")
    print(f"YOUTUBE_CLIENT_SECRET = {creds.client_secret}")
    print(f"YOUTUBE_REFRESH_TOKEN = {creds.refresh_token}")


if __name__ == "__main__":
    main()
