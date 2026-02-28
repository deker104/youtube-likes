#!/usr/bin/env python3
"""Export YouTube liked videos to CSV ordered by the date they were liked."""

from __future__ import annotations

import argparse
import csv
import os
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import google_auth_httplib2
import httplib2
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/youtube.readonly"]
PLAYLIST_ID_LIKED = "LL"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export YouTube liked videos ordered by liked timestamp."
    )
    parser.add_argument(
        "--client-secret",
        default="client_secret.json",
        help="Path to OAuth client secret JSON (default: client_secret.json).",
    )
    parser.add_argument(
        "--token",
        default="token.json",
        help="Path to token cache JSON (default: token.json).",
    )
    parser.add_argument(
        "--output",
        default="liked_videos.csv",
        help="Output CSV path (default: liked_videos.csv).",
    )
    parser.add_argument(
        "--proxy",
        default=None,
        help=(
            "Optional HTTP proxy in host:port or URL form. "
            "If omitted, direct connection is used."
        ),
    )
    parser.add_argument(
        "--descending",
        action="store_true",
        help="Sort newest liked first (default: oldest liked first).",
    )
    return parser.parse_args()


def normalize_proxy(proxy: str | None) -> tuple[str, int, str] | None:
    if not proxy:
        return None
    proxy_url = proxy if "://" in proxy else f"http://{proxy}"
    parsed = urlparse(proxy_url)
    if not parsed.hostname or not parsed.port:
        raise ValueError(
            f"Invalid proxy value: {proxy!r}. Use host:port or full URL."
        )
    return parsed.hostname, parsed.port, proxy_url


def configure_proxy_env(proxy_url: str | None) -> None:
    keys = ["HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"]
    for key in keys:
        os.environ.pop(key, None)
    if proxy_url:
        for key in keys:
            os.environ[key] = proxy_url


def load_credentials(client_secret: Path, token_path: Path) -> Credentials:
    creds: Credentials | None = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    else:
        if not client_secret.exists():
            raise FileNotFoundError(
                f"Missing OAuth client secret file: {client_secret}. "
                "Create a Desktop OAuth client in Google Cloud Console and "
                "save it as client_secret.json."
            )
        flow = InstalledAppFlow.from_client_secrets_file(str(client_secret), SCOPES)
        creds = flow.run_local_server(port=0)

    token_path.write_text(creds.to_json(), encoding="utf-8")
    return creds


def build_youtube_service(
    creds: Credentials, proxy_config: tuple[str, int, str] | None
) -> Any:
    if proxy_config:
        proxy_host, proxy_port, _ = proxy_config
        proxy_info = httplib2.ProxyInfo(
            proxy_type=httplib2.socks.PROXY_TYPE_HTTP,
            proxy_host=proxy_host,
            proxy_port=proxy_port,
        )
        http = httplib2.Http(proxy_info=proxy_info)
    else:
        http = httplib2.Http()
    authed_http = google_auth_httplib2.AuthorizedHttp(creds, http=http)
    return build("youtube", "v3", http=authed_http, cache_discovery=False)


def fetch_liked_videos(youtube: Any) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    request = youtube.playlistItems().list(
        part="snippet,contentDetails",
        playlistId=PLAYLIST_ID_LIKED,
        maxResults=50,
    )

    while request is not None:
        response = request.execute()
        for item in response.get("items", []):
            snippet = item.get("snippet", {})
            resource_id = snippet.get("resourceId", {})
            video_id = resource_id.get("videoId") or item.get("contentDetails", {}).get(
                "videoId", ""
            )
            rows.append(
                {
                    "liked_at": snippet.get("publishedAt", ""),
                    "video_id": video_id,
                    "title": snippet.get("title", ""),
                    "url": f"https://www.youtube.com/watch?v={video_id}",
                }
            )
        request = youtube.playlistItems().list_next(request, response)

    return rows


def save_csv(rows: list[dict[str, str]], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["liked_at", "video_id", "title", "url"])
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    args = parse_args()
    client_secret = Path(args.client_secret).expanduser().resolve()
    token_path = Path(args.token).expanduser().resolve()
    output = Path(args.output).expanduser().resolve()

    try:
        proxy_config = normalize_proxy(args.proxy)
        configure_proxy_env(proxy_config[2] if proxy_config else None)

        creds = load_credentials(client_secret, token_path)
        youtube = build_youtube_service(creds, proxy_config)
        rows = fetch_liked_videos(youtube)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    rows.sort(key=lambda row: row["liked_at"], reverse=args.descending)
    save_csv(rows, output)
    print(f"Saved {len(rows)} liked videos to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
