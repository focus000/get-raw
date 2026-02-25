import re
import xml.etree.ElementTree as ET
from urllib.parse import parse_qs, urlparse

import httpx

from get_raw.extractors.base import BaseExtractor, MediaItem


class ApplePodcastExtractor(BaseExtractor):
    URL_PATTERNS = [
        re.compile(r"podcasts\.apple\.com/.+/podcast/.+/id(\d+)"),
    ]

    _LOOKUP_URL = "https://itunes.apple.com/lookup"
    _LOOKUP_LIMIT = 300

    def extract(self, url: str) -> MediaItem:
        podcast_id, episode_id = self._parse_url(url)
        item = self._lookup_via_api(podcast_id, episode_id)
        if item is None:
            item = self._fallback_via_rss(podcast_id, episode_id)
        return item

    def _parse_url(self, url: str) -> tuple[str, str]:
        match = self.URL_PATTERNS[0].search(url)
        if not match:
            raise ValueError(f"Cannot parse Apple Podcast URL: {url}")
        podcast_id = match.group(1)
        parsed = urlparse(url)
        params = parse_qs(parsed.query)
        episode_ids = params.get("i")
        if not episode_ids:
            raise ValueError(f"Missing episode id (i= parameter) in URL: {url}")
        return podcast_id, episode_ids[0]

    def _lookup_via_api(self, podcast_id: str, episode_id: str) -> MediaItem | None:
        resp = httpx.get(
            self._LOOKUP_URL,
            params={
                "id": podcast_id,
                "entity": "podcastEpisode",
                "limit": self._LOOKUP_LIMIT,
            },
            follow_redirects=True,
        )
        resp.raise_for_status()
        data = resp.json()

        feed_url = None
        for result in data.get("results", []):
            if result.get("wrapperType") == "collection":
                feed_url = result.get("feedUrl")
                continue
            if str(result.get("trackId")) == episode_id:
                episode_url = result["episodeUrl"]
                title = result.get("trackName", "episode")
                filename = self._build_filename(title, episode_url)
                return MediaItem(
                    url=episode_url,
                    filename=filename,
                    title=title,
                    media_type=result.get("episodeContentType", "audio/mpeg"),
                )

        # Store feed_url for fallback
        self._feed_url = feed_url
        return None

    def _fallback_via_rss(self, podcast_id: str, episode_id: str) -> MediaItem:
        feed_url = getattr(self, "_feed_url", None)
        if not feed_url:
            # Fetch just the podcast info to get feedUrl
            resp = httpx.get(
                self._LOOKUP_URL,
                params={"id": podcast_id},
                follow_redirects=True,
            )
            resp.raise_for_status()
            data = resp.json()
            results = data.get("results", [])
            if not results:
                raise ValueError(f"Podcast {podcast_id} not found")
            feed_url = results[0].get("feedUrl")
            if not feed_url:
                raise ValueError(f"No RSS feed URL for podcast {podcast_id}")

        resp = httpx.get(feed_url, follow_redirects=True)
        resp.raise_for_status()
        root = ET.fromstring(resp.text)

        for item in root.iter("item"):
            enclosure = item.find("enclosure")
            if enclosure is None:
                continue
            episode_url = enclosure.get("url", "")
            title_el = item.find("title")
            title = title_el.text if title_el is not None and title_el.text else "episode"
            # RSS doesn't have trackId, so we try all episodes.
            # We match by checking if the iTunes API episode_id appears in guid or
            # we just return based on positional match. For robustness, return the
            # episode whose guid contains the episode_id.
            guid_el = item.find("guid")
            guid = guid_el.text if guid_el is not None and guid_el.text else ""
            if episode_id in guid or episode_id in episode_url:
                filename = self._build_filename(title, episode_url)
                return MediaItem(
                    url=episode_url,
                    filename=filename,
                    title=title,
                    media_type=enclosure.get("type", "audio/mpeg"),
                )

        raise ValueError(
            f"Episode {episode_id} not found in podcast {podcast_id} "
            "(not in API results or RSS feed)"
        )

    def _build_filename(self, title: str, url: str) -> str:
        # Extract extension from URL
        path = urlparse(url).path
        ext = ""
        if "." in path.split("/")[-1]:
            ext = "." + path.split("/")[-1].rsplit(".", 1)[1]
        # Sanitize title for filename
        safe_title = re.sub(r'[<>:"/\\|?*]', "_", title).strip()
        if not safe_title:
            safe_title = "episode"
        return safe_title + ext
