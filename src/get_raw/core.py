import sys

from get_raw.extractors import get_extractor


def process_url(url: str) -> None:
    extractor = get_extractor(url)
    item = extractor.extract(url)
    sys.stderr.write(f"Title: {item.title}\n")

    if item.content is not None:
        sys.stdout.write(item.content)
    else:
        # Binary content (e.g. video) — stream from URL
        import httpx

        with httpx.stream("GET", item.url, follow_redirects=True) as resp:
            resp.raise_for_status()
            for chunk in resp.iter_bytes(chunk_size=65536):
                sys.stdout.buffer.write(chunk)
