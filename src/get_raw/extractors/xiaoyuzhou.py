import json
import re
from urllib.parse import urlparse

import httpx

from get_raw.extractors.base import BaseExtractor, MediaItem


class XiaoyuzhouExtractor(BaseExtractor):
    URL_PATTERNS = [re.compile(r"xiaoyuzhoufm\.com/episode/([a-f0-9]+)")]

    def extract(self, url: str) -> MediaItem:
        resp = httpx.get(url, follow_redirects=True)
        resp.raise_for_status()

        match = re.search(
            r'<script\s+id="__NEXT_DATA__"[^>]*>(.*?)</script>',
            resp.text,
            re.DOTALL,
        )
        if not match:
            raise ValueError(f"Cannot find __NEXT_DATA__ in page: {url}")

        data = json.loads(match.group(1))
        episode = data["props"]["pageProps"]["episode"]
        title = episode.get("title", "episode")
        audio_url = episode["enclosure"]["url"]
        filename = self._build_filename(title, audio_url)
        return MediaItem(
            url=audio_url,
            filename=filename,
            title=title,
            media_type="audio/mp4",
        )

    def _build_filename(self, title: str, url: str) -> str:
        path = urlparse(url).path
        ext = ""
        if "." in path.split("/")[-1]:
            ext = "." + path.split("/")[-1].rsplit(".", 1)[1]
        safe_title = re.sub(r'[<>:"/\\|?*]', "_", title).strip()
        if not safe_title:
            safe_title = "episode"
        return safe_title + ext
