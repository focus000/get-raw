from get_raw.extractors.apple_podcast import ApplePodcastExtractor
from get_raw.extractors.base import BaseExtractor
from get_raw.extractors.x_twitter import XTwitterExtractor
from get_raw.extractors.xiaoyuzhou import XiaoyuzhouExtractor

_EXTRACTORS: list[type[BaseExtractor]] = [
    ApplePodcastExtractor,
    XiaoyuzhouExtractor,
    XTwitterExtractor,
]


def get_extractor(url: str) -> BaseExtractor:
    for ext_cls in _EXTRACTORS:
        if ext_cls.can_handle(url):
            return ext_cls()
    raise ValueError(f"Unsupported URL: {url}")
