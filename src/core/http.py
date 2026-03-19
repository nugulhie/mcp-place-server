from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx

# 공통 타임아웃 (connect 5s, read 30s)
_TIMEOUT = httpx.Timeout(connect=10.0, read=60.0, write=10.0, pool=10.0)


@asynccontextmanager
async def figma_client(access_token: str) -> AsyncGenerator[httpx.AsyncClient, None]:
    """Figma API용 AsyncClient를 생성하는 컨텍스트 매니저."""
    headers = {"X-Figma-Token": access_token}
    async with httpx.AsyncClient(headers=headers, timeout=_TIMEOUT) as client:
        yield client


@asynccontextmanager
async def notion_client(api_key: str, version: str) -> AsyncGenerator[httpx.AsyncClient, None]:
    """Notion API용 AsyncClient를 생성하는 컨텍스트 매니저."""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Notion-Version": version,
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(headers=headers, timeout=_TIMEOUT) as client:
        yield client


@asynccontextmanager
async def asana_client(access_token: str) -> AsyncGenerator[httpx.AsyncClient, None]:
    """Asana API용 AsyncClient를 생성하는 컨텍스트 매니저."""
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(headers=headers, timeout=_TIMEOUT) as client:
        yield client
