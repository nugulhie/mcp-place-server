from __future__ import annotations

import json
from typing import Any

from src.core.config import NotionSettings
from src.core.http import notion_client


class NotionService:
    """Notion API 호출을 담당하는 서비스 레이어."""

    def __init__(self, settings: NotionSettings) -> None:
        self._settings = settings

    # ── 검색 ────────────────────────────────────────────────────────────────

    async def search(self, query: str = "", filter_type: str = "page") -> dict[str, Any]:
        payload: dict[str, Any] = {
            "filter": {"value": filter_type, "property": "object"},
            "page_size": 20,
        }
        if query:
            payload["query"] = query

        async with notion_client(self._settings.api_key, self._settings.version) as client:
            resp = await client.post(f"{self._settings.base_url}/search", json=payload)
            resp.raise_for_status()
            results = resp.json().get("results", [])

        return {"count": len(results), "items": [_summarize_page(r) for r in results]}

    # ── 페이지 ──────────────────────────────────────────────────────────────

    async def get_page(self, page_id: str) -> dict[str, Any]:
        async with notion_client(self._settings.api_key, self._settings.version) as client:
            resp = await client.get(f"{self._settings.base_url}/pages/{page_id}")
            resp.raise_for_status()
            return _summarize_page(resp.json())

    async def get_page_content(self, page_id: str) -> dict[str, Any]:
        blocks: list[dict[str, Any]] = []
        cursor: str | None = None

        async with notion_client(self._settings.api_key, self._settings.version) as client:
            while True:
                params: dict[str, Any] = {"page_size": 100}
                if cursor:
                    params["start_cursor"] = cursor

                resp = await client.get(
                    f"{self._settings.base_url}/blocks/{page_id}/children",
                    params=params,
                )
                resp.raise_for_status()
                data = resp.json()
                blocks.extend(data.get("results", []))

                if not data.get("has_more"):
                    break
                cursor = data.get("next_cursor")

        return {
            "page_id": page_id,
            "block_count": len(blocks),
            "blocks": [_summarize_block(b) for b in blocks],
        }

    async def create_page(
        self, parent_page_id: str, title: str, content: str = ""
    ) -> dict[str, Any]:
        children: list[dict[str, Any]] = []
        if content:
            children.append(
                {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {"rich_text": [{"type": "text", "text": {"content": content}}]},
                }
            )

        payload: dict[str, Any] = {
            "parent": {"page_id": parent_page_id},
            "properties": {"title": {"title": [{"type": "text", "text": {"content": title}}]}},
            "children": children,
        }

        async with notion_client(self._settings.api_key, self._settings.version) as client:
            resp = await client.post(f"{self._settings.base_url}/pages", json=payload)
            resp.raise_for_status()
            data = resp.json()

        return {"id": data.get("id"), "url": data.get("url"), "title": title}

    async def update_page_title(self, page_id: str, new_title: str) -> dict[str, Any]:
        payload = {
            "properties": {"title": {"title": [{"type": "text", "text": {"content": new_title}}]}}
        }

        async with notion_client(self._settings.api_key, self._settings.version) as client:
            resp = await client.patch(f"{self._settings.base_url}/pages/{page_id}", json=payload)
            resp.raise_for_status()
            data = resp.json()

        return {"id": data.get("id"), "url": data.get("url"), "title": new_title}

    # ── 데이터베이스 ─────────────────────────────────────────────────────────

    async def get_database(self, database_id: str) -> dict[str, Any]:
        async with notion_client(self._settings.api_key, self._settings.version) as client:
            resp = await client.get(f"{self._settings.base_url}/databases/{database_id}")
            resp.raise_for_status()
            data = resp.json()

        return {
            "id": data.get("id"),
            "title": _extract_plain_text(data.get("title", [])),
            "properties": list(data.get("properties", {}).keys()),
        }

    async def query_database(
        self,
        database_id: str,
        filter_json: str = "",
        sorts_json: str = "",
        page_size: int = 20,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"page_size": min(page_size, 100)}
        if filter_json:
            payload["filter"] = json.loads(filter_json)
        if sorts_json:
            payload["sorts"] = json.loads(sorts_json)

        async with notion_client(self._settings.api_key, self._settings.version) as client:
            resp = await client.post(
                f"{self._settings.base_url}/databases/{database_id}/query",
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()

        results = data.get("results", [])
        return {
            "count": len(results),
            "has_more": data.get("has_more", False),
            "items": [_summarize_page(r) for r in results],
        }

    async def query_database_raw(self, database_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """내부 용도: 원시 payload로 DB 쿼리."""
        async with notion_client(self._settings.api_key, self._settings.version) as client:
            resp = await client.post(
                f"{self._settings.base_url}/databases/{database_id}/query",
                json=payload,
            )
            resp.raise_for_status()
            return resp.json()

    async def create_database_page(
        self, database_id: str, properties: dict[str, Any]
    ) -> dict[str, Any]:
        """데이터베이스에 새 행(페이지)을 추가합니다."""
        payload = {"parent": {"database_id": database_id}, "properties": properties}

        async with notion_client(self._settings.api_key, self._settings.version) as client:
            resp = await client.post(f"{self._settings.base_url}/pages", json=payload)
            resp.raise_for_status()
            return resp.json()


# ── 순수 헬퍼 (서비스 내부 전용) ────────────────────────────────────────────────


def _extract_plain_text(rich_text: list[dict[str, Any]]) -> str:
    return "".join(t.get("plain_text", "") for t in rich_text)


def _summarize_page(page: dict[str, Any]) -> dict[str, Any]:
    props = page.get("properties", {})
    title = ""
    for prop in props.values():
        if prop.get("type") == "title":
            title = _extract_plain_text(prop.get("title", []))
            break
    if not title:
        title = _extract_plain_text(page.get("title", []))

    return {
        "id": page.get("id"),
        "object": page.get("object"),
        "title": title,
        "url": page.get("url"),
        "created_time": page.get("created_time"),
        "last_edited_time": page.get("last_edited_time"),
    }


def _summarize_block(block: dict[str, Any]) -> dict[str, Any]:
    block_type = block.get("type", "unknown")
    rich_text = block.get(block_type, {}).get("rich_text", [])
    return {
        "id": block.get("id"),
        "type": block_type,
        "text": _extract_plain_text(rich_text),
        "has_children": block.get("has_children", False),
    }
