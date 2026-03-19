from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class FigmaSettings:
    access_token: str = field(default_factory=lambda: os.environ["FIGMA_ACCESS_TOKEN"])
    base_url: str = "https://api.figma.com/v1"


@dataclass(frozen=True)
class NotionSettings:
    api_key: str = field(default_factory=lambda: os.environ["NOTION_API_KEY"])
    version: str = "2022-06-28"
    base_url: str = "https://api.notion.com/v1"


@dataclass(frozen=True)
class AsanaSettings:
    access_token: str = field(default_factory=lambda: os.environ.get("ASANA_ACCESS_TOKEN", ""))
    base_url: str = "https://app.asana.com/api/1.0"

    @property
    def enabled(self) -> bool:
        return bool(self.access_token)


@dataclass(frozen=True)
class Settings:
    figma: FigmaSettings = field(default_factory=FigmaSettings)
    notion: NotionSettings = field(default_factory=NotionSettings)
    asana: AsanaSettings = field(default_factory=AsanaSettings)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """앱 전체에서 공유하는 싱글턴 설정 객체를 반환합니다."""
    return Settings()
