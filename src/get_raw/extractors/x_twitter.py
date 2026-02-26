import os
import re

import httpx

from get_raw.extractors.base import BaseExtractor, MediaItem

_CDP_PORT = int(os.environ.get("GET_RAW_CDP_PORT", 9222))
_CDP_ENDPOINT = f"http://localhost:{_CDP_PORT}"
_CDP_PROFILE_DIR = os.path.join(os.path.expanduser("~"), ".get-raw", "chrome-cdp-profile")

_CHROME_LAUNCH_HINT = f"""\
Could not connect to Chrome DevTools on port {_CDP_PORT}.

Chrome requires a non-default --user-data-dir for remote debugging.
Launch Chrome with:

  macOS:
    /Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome \\
      --remote-debugging-port={_CDP_PORT} \\
      --remote-debugging-address=127.0.0.1 \\
      --user-data-dir="{_CDP_PROFILE_DIR}"

  Linux:
    google-chrome \\
      --remote-debugging-port={_CDP_PORT} \\
      --remote-debugging-address=127.0.0.1 \\
      --user-data-dir="{_CDP_PROFILE_DIR}"

Then log in to X/Twitter in that browser before running get-raw.
(Your login session is saved in the profile dir across restarts.)
Tip: Override port with GET_RAW_CDP_PORT env var.
"""


def _cdp_port_is_open() -> bool:
    """Check that a Chrome CDP endpoint is actually listening on the port."""
    try:
        resp = httpx.get(
            f"{_CDP_ENDPOINT}/json/version", timeout=2, trust_env=False
        )
        return "webSocketDebuggerUrl" in resp.json()
    except (httpx.HTTPError, ValueError, KeyError):
        return False

_TWEET_RE = re.compile(r"(?:x|twitter)\.com/.+/status/(\d+)")
_ARTICLE_RE = re.compile(r"(?:x|twitter)\.com/i/article/(\d+)")
_ARTICLE_LINK_RE = re.compile(r"https?://(?:x|twitter)\.com/i/article/(\d+)")


def _sanitize_filename(name: str) -> str:
    name = re.sub(r'[<>:"/\\|?*]', "_", name)
    return name[:200].strip()


class XTwitterExtractor(BaseExtractor):
    URL_PATTERNS = [
        _TWEET_RE,
        _ARTICLE_RE,
    ]

    def extract(self, url: str) -> MediaItem:
        article_match = _ARTICLE_RE.search(url)
        if article_match:
            return self._extract_article(article_match.group(1), url)

        tweet_match = _TWEET_RE.search(url)
        if not tweet_match:
            raise ValueError(f"Cannot parse tweet/article ID from URL: {url}")

        tweet_id = tweet_match.group(1)
        return self._extract_tweet(tweet_id, url)

    def _extract_tweet(self, tweet_id: str, original_url: str) -> MediaItem:
        api_url = f"https://cdn.syndication.twimg.com/tweet-result?id={tweet_id}&token=1"
        resp = httpx.get(api_url, follow_redirects=True)
        resp.raise_for_status()
        data = resp.json()

        # Check if the tweet contains an article link
        text = data.get("text", "")
        article_link = _ARTICLE_LINK_RE.search(text)
        if article_link:
            return self._extract_article(article_link.group(1), original_url)

        # Also check entities for article URLs
        for entity_url in data.get("entities", {}).get("urls", []):
            expanded = entity_url.get("expanded_url", "")
            article_link = _ARTICLE_LINK_RE.search(expanded)
            if article_link:
                return self._extract_article(article_link.group(1), original_url)

        return self._tweet_to_media_item(data, original_url)

    def _tweet_to_media_item(self, data: dict, original_url: str) -> MediaItem:
        author_name = data.get("user", {}).get("name", "Unknown")
        author_handle = data.get("user", {}).get("screen_name", "unknown")
        created_at = data.get("created_at", "")
        text = data.get("text", "")

        lines = [
            f"# @{author_handle} ({author_name})",
            "",
            f"> {created_at}",
            "",
            text,
        ]

        # Add media
        media_items = data.get("mediaDetails", [])
        if media_items:
            lines.append("")
            lines.append("## Media")
            lines.append("")
            for m in media_items:
                media_url = m.get("media_url_https", "")
                if m.get("type") == "video":
                    variants = m.get("video_info", {}).get("variants", [])
                    mp4s = [v for v in variants if v.get("content_type") == "video/mp4"]
                    if mp4s:
                        best = max(mp4s, key=lambda v: v.get("bitrate", 0))
                        media_url = best["url"]
                lines.append(f"![media]({media_url})")

        # Add quoted tweet
        quoted = data.get("quoted_tweet")
        if quoted:
            q_author = quoted.get("user", {}).get("screen_name", "unknown")
            q_text = quoted.get("text", "")
            lines.append("")
            lines.append(f"## Quoted (@{q_author})")
            lines.append("")
            for q_line in q_text.splitlines():
                lines.append(f"> {q_line}")

        lines.append("")
        lines.append(f"[Original tweet]({original_url})")

        markdown = "\n".join(lines)
        tweet_id_match = _TWEET_RE.search(original_url)
        tid = tweet_id_match.group(1) if tweet_id_match else "tweet"
        title = f"@{author_handle} - {tid}"
        filename = _sanitize_filename(title) + ".md"

        return MediaItem(
            url=original_url,
            filename=filename,
            title=title,
            media_type="text/markdown",
            content=markdown,
        )

    def _extract_article(self, article_id: str, original_url: str) -> MediaItem:
        from playwright.sync_api import sync_playwright  # lazy import

        if not _cdp_port_is_open():
            raise RuntimeError(_CHROME_LAUNCH_HINT)

        article_url = f"https://x.com/i/article/{article_id}"

        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(_CDP_ENDPOINT)
            context = browser.contexts[0]  # user's logged-in context
            page = context.new_page()
            try:
                page.goto(article_url, wait_until="domcontentloaded")
                # Wait for article content to render (X keeps streams open,
                # so "networkidle" never fires)
                page.wait_for_timeout(5000)
                if "/login" in page.url:
                    raise RuntimeError(
                        "X redirected to login. Please log in to X/Twitter "
                        "in the Chrome instance first."
                    )
                title, markdown = self._extract_article_from_page(page)
            finally:
                page.close()  # close the tab, not the browser
            # intentionally not calling browser.close()

        if not title:
            raise RuntimeError(f"Failed to extract article from {article_url}")
        return self._article_media_item(title, markdown, article_url, original_url)

    def _extract_article_from_page(self, page) -> tuple[str | None, str]:
        result = page.evaluate("""() => {
            // X Articles use data-testid attributes, not semantic HTML
            const titleEl = document.querySelector('[data-testid="twitter-article-title"]');
            const title = titleEl ? titleEl.innerText.trim() : null;

            const richText = document.querySelector('[data-testid="twitterArticleRichTextView"]');
            if (!richText && !title) return null;

            const body = richText ? richText.innerText.trim() : '';

            // Collect images from the article view
            const articleView = document.querySelector('[data-testid="twitterArticleReadView"]');
            const imgs = [];
            if (articleView) {
                articleView.querySelectorAll('[data-testid="tweetPhoto"] img').forEach(img => {
                    if (img.src) imgs.push(img.src);
                });
            }

            return { title, body, imgs };
        }""")

        if not result:
            return None, ""

        title = result.get("title") or "X Article"
        body = result.get("body", "")
        imgs = result.get("imgs", [])

        parts = [f"# {title}", "", body]
        if imgs:
            parts.append("")
            for img in imgs:
                parts.append(f"![image]({img})")

        markdown = "\n".join(parts)
        return title, markdown

    def _article_media_item(
        self, title: str, markdown: str, article_url: str, original_url: str
    ) -> MediaItem:
        markdown += f"\n\n[Original article]({original_url})"
        filename = _sanitize_filename(title) + ".md"
        return MediaItem(
            url=original_url,
            filename=filename,
            title=title,
            media_type="text/markdown",
            content=markdown,
        )
