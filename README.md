# get-raw

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)

CLI tool for downloading raw media from URLs.

## Setup

Requires [mise](https://mise.jdx.dev/) (provides Python 3.14 + uv):

```bash
mise install
```

## Usage

```bash
mise exec -- uv run get-raw <url>
```

## Supported Sources

- **Apple Podcasts** — download individual episodes by URL
  ```
  https://podcasts.apple.com/us/podcast/.../id{podcast_id}?i={episode_id}
  ```
- **小宇宙 FM (Xiaoyuzhou)** — download podcast episodes by URL
  ```
  https://www.xiaoyuzhoufm.com/episode/{episode_id}
  ```
- **X/Twitter** — download tweets and articles as Markdown
  ```
  https://x.com/{user}/status/{tweet_id}
  https://x.com/i/article/{article_id}
  ```
  Tweets work without login. Articles require Chrome running with remote debugging:

  ```bash
  # macOS
  /Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome \
    --remote-debugging-port=9222 \
    --remote-debugging-address=127.0.0.1 \
    --user-data-dir="$HOME/.get-raw/chrome-cdp-profile"

  # Linux
  google-chrome \
    --remote-debugging-port=9222 \
    --remote-debugging-address=127.0.0.1 \
    --user-data-dir="$HOME/.get-raw/chrome-cdp-profile"
  ```

  Log in to X/Twitter in that browser once — the session is saved in the profile dir across restarts.
  Override the port with `GET_RAW_CDP_PORT` env var.

## Adding New Sources

1. Create `src/get_raw/extractors/your_source.py` implementing `BaseExtractor`
2. Register it in `src/get_raw/extractors/__init__.py`
