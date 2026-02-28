# YouTube Likes Exporter

Exports your YouTube liked videos to CSV, ordered by the date you liked them.

## What this script does

- Authenticates with your YouTube account via OAuth.
- Reads the built-in `Liked videos` playlist (`LL`).
- Saves a CSV with columns: `liked_at`, `video_id`, `title`, `url`.
- Works without proxy by default; proxy is optional.

## Requirements

- Python 3.14+
- [uv](https://docs.astral.sh/uv/)
- A Google Cloud project with:
  - YouTube Data API v3 enabled
  - OAuth consent screen configured
  - OAuth Client ID of type **Desktop app**

## 1) Google Cloud setup (one-time)

1. Open Google Cloud Console for your project.
2. Go to `APIs & Services -> Library` and enable **YouTube Data API v3**.
3. Go to `APIs & Services -> OAuth consent screen`:
   - User type: **External**
   - Publishing status: **Testing**
   - Add your Google account as a **Test user**
4. Go to `APIs & Services -> Credentials`.
5. Click `Create credentials -> OAuth client ID`.
6. Choose **Desktop app**, create it, and download JSON.
7. Save downloaded JSON as:
   - `client_secret.json` in this project root.

## 2) Install dependencies

```bash
cd /Users/dshindov/Code/youtube-likes
uv sync
```

## 3) Run export

Oldest liked first (default, no proxy):

```bash
cd /Users/dshindov/Code/youtube-likes
uv run export_liked_videos.py --output liked_videos.csv
```

Newest liked first (no proxy):

```bash
cd /Users/dshindov/Code/youtube-likes
uv run export_liked_videos.py --output liked_videos.csv --descending
```

Use HTTP proxy (optional):

```bash
cd /Users/dshindov/Code/youtube-likes
uv run export_liked_videos.py --proxy 127.0.0.1:2080 --output liked_videos.csv
```

On first run, a browser window opens for OAuth login/consent.  
After successful auth, `token.json` is created and reused for future runs.

## Output

- CSV file: `liked_videos.csv`
- Columns:
  - `liked_at` (UTC, ISO-8601)
  - `video_id`
  - `title`
  - `url`

## Troubleshooting

- Error: `Missing OAuth client secret file ... client_secret.json`
  - Place your OAuth Desktop client JSON at `./client_secret.json`.

- Error: `'NoneType' object has no attribute 'PROXY_TYPE_HTTP'`
  - Ensure dependencies are synced with `uv sync` (includes `pysocks`).

- Proxy connection/auth problems
  - Confirm proxy is reachable and supports HTTP proxying.
  - You can pass URL form, e.g. `--proxy http://127.0.0.1:2080`.

## Notes

- `client_secret.json`, `token.json`, and `liked_videos.csv` are gitignored.
- The script uses scope: `https://www.googleapis.com/auth/youtube.readonly`.
