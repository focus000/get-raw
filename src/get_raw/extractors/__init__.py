from get_raw.extractors.apple_podcast import ApplePodcastExtractor
from get_raw.extractors.base import BaseExtractor

_EXTRACTORS: list[type[BaseExtractor]] = [
    ApplePodcastExtractor,
]


def get_extractor(url: str) -> BaseExtractor:
    for ext_cls in _EXTRACTORS:
        if ext_cls.can_handle(url):
            return ext_cls()
    raise ValueError(f"Unsupported URL: {url}")
