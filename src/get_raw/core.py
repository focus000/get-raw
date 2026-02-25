from pathlib import Path

from get_raw.downloader import download
from get_raw.extractors import get_extractor


def process_url(url: str, output_dir: Path) -> Path:
    extractor = get_extractor(url)
    item = extractor.extract(url)
    print(f"Title: {item.title}")
    print(f"Downloading: {item.filename}")
    dest = download(item, output_dir)
    print(f"Saved to: {dest}")
    return dest
