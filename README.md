# get-raw

CLI tool for downloading raw media from URLs.

## Setup

Requires [mise](https://mise.jdx.dev/) (provides Python 3.14 + uv):

```bash
mise install
```

## Usage

```bash
# Download to current directory
mise exec -- uv run get-raw <url>

# Download to a specific directory
mise exec -- uv run get-raw <url> -o ~/Downloads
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

## Adding New Sources

1. Create `src/get_raw/extractors/your_source.py` implementing `BaseExtractor`
2. Register it in `src/get_raw/extractors/__init__.py`
