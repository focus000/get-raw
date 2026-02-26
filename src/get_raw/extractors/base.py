import re
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class MediaItem:
    url: str
    filename: str
    title: str
    media_type: str
    content: str | None = None


class BaseExtractor(ABC):
    URL_PATTERNS: list[re.Pattern[str]] = []

    @classmethod
    def can_handle(cls, url: str) -> bool:
        return any(p.search(url) for p in cls.URL_PATTERNS)

    @abstractmethod
    def extract(self, url: str) -> MediaItem: ...
