import sys
from pathlib import Path

import httpx

from get_raw.extractors.base import MediaItem


def download(item: MediaItem, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    dest = output_dir / item.filename

    if item.content is not None:
        dest.write_text(item.content, encoding="utf-8")
        return dest

    with httpx.stream("GET", item.url, follow_redirects=True) as resp:
        resp.raise_for_status()
        total = int(resp.headers.get("content-length", 0))
        downloaded = 0

        with open(dest, "wb") as f:
            for chunk in resp.iter_bytes(chunk_size=65536):
                f.write(chunk)
                downloaded += len(chunk)
                _print_progress(downloaded, total)

    if total:
        sys.stderr.write("\n")
    return dest


def _print_progress(downloaded: int, total: int) -> None:
    if not total:
        mb = downloaded / (1024 * 1024)
        sys.stderr.write(f"\r  {mb:.1f} MB downloaded")
        sys.stderr.flush()
        return

    pct = downloaded / total * 100
    mb_down = downloaded / (1024 * 1024)
    mb_total = total / (1024 * 1024)
    bar_len = 30
    filled = int(bar_len * downloaded / total)
    bar = "█" * filled + "░" * (bar_len - filled)
    sys.stderr.write(f"\r  {bar} {pct:5.1f}%  {mb_down:.1f}/{mb_total:.1f} MB")
    sys.stderr.flush()
