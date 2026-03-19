from __future__ import annotations

import asyncio
from typing import Any

import httpx
from fastmcp import FastMCP

from src.core.config import get_settings
from src.services.figma import FigmaService, parse_figma_url
from src.services.notion import NotionService, _summarize_page

project_mcp = FastMCP("Project MCP")

_figma = FigmaService(get_settings().figma)
_notion = NotionService(get_settings().notion)


# ── 유틸리티 ────────────────────────────────────────────────────────────────


@project_mcp.tool()
async def parse_figma_url_tool(figma_url: str) -> dict:
    """Figma URL에서 file_key와 node_id를 추출합니다.
    추출한 값으로 다른 Figma 도구를 바로 호출할 수 있습니다.

    Args:
        figma_url: Figma 파일 URL (예: https://www.figma.com/design/abc123/FileName?node-id=1-2)
    """
    return parse_figma_url(figma_url)


@project_mcp.tool()
async def get_my_figma_info() -> dict:
    """현재 Figma 계정 정보와 소속 팀 목록을 가져옵니다.
    팀 ID를 알면 프로젝트 → 파일 순으로 탐색할 수 있습니다.
    """
    return await _figma.get_recent_files()


# ── 통합 검색 ───────────────────────────────────────────────────────────────


@project_mcp.tool()
async def search_all(query: str) -> dict:
    """Figma와 Notion을 동시에 검색합니다.
    Notion에서 페이지와 데이터베이스를 검색하고, 결과를 통합 반환합니다.

    Args:
        query: 검색 키워드
    """
    notion_pages, notion_dbs = await asyncio.gather(
        _notion.search(query, "page"),
        _notion.search(query, "database"),
    )
    return {
        "notion_pages": notion_pages,
        "notion_databases": notion_dbs,
        "tip": "Figma 파일을 찾으려면 get_my_figma_info로 팀을 확인한 뒤 팀/프로젝트/파일 순으로 탐색하세요.",
    }


@project_mcp.tool()
async def get_figma_file_from_url(figma_url: str, depth: int = 2) -> dict:
    """Figma URL을 받아 파일 구조를 바로 가져옵니다.
    URL에 node-id가 포함되어 있으면 해당 노드의 세부 정보도 함께 반환합니다.

    Args:
        figma_url: Figma 파일 URL
        depth: 트리 탐색 깊이 (기본값 2)
    """
    parsed = parse_figma_url(figma_url)
    file_key = parsed.get("file_key")
    if not file_key:
        return {"error": "유효한 Figma URL이 아닙니다."}

    node_id = parsed.get("node_id")

    if node_id:
        file_info, node_info = await asyncio.gather(
            _figma.get_file(file_key, depth=1),
            _figma.get_file_nodes(file_key, node_id, depth=depth),
        )
        return {
            "file": file_info,
            "target_node": node_info,
            "parsed": parsed,
        }

    file_info = await _figma.get_file(file_key, depth=depth)
    return {"file": file_info, "parsed": parsed}


@project_mcp.tool()
async def get_figma_node_from_url(figma_url: str, depth: int | None = None) -> dict:
    """Figma URL에 포함된 특정 노드의 세부 정보를 가져옵니다.

    Args:
        figma_url: node-id가 포함된 Figma URL
        depth: 트리 탐색 깊이 (기본값 None=전체)
    """
    parsed = parse_figma_url(figma_url)
    file_key = parsed.get("file_key")
    node_id = parsed.get("node_id")
    if not file_key or not node_id:
        return {"error": "URL에서 file_key 또는 node_id를 추출할 수 없습니다.", "parsed": parsed}

    return await _figma.get_file_nodes(file_key, node_id, depth=depth)


# ── 통합 조회 (기존) ────────────────────────────────────────────────────────


@project_mcp.tool()
async def get_project_overview(
    figma_file_key: str,
    notion_page_id: str,
) -> dict:
    """Figma 파일과 Notion 페이지를 동시에 읽어 프로젝트 전체 현황을 요약합니다.

    Args:
        figma_file_key: Figma 파일 키 (URL에서 추출) 또는 Figma URL
        notion_page_id: Notion 페이지 ID
    """
    # figma_file_key가 URL이면 자동 파싱
    if "figma.com" in figma_file_key:
        parsed = parse_figma_url(figma_file_key)
        figma_file_key = parsed.get("file_key") or figma_file_key

    figma_data, notion_data = await asyncio.gather(
        _figma.get_file(figma_file_key),
        _notion.get_page(notion_page_id),
    )

    return {
        "figma": figma_data,
        "notion": notion_data,
        "summary": (
            f"프로젝트 '{figma_data.get('name')}' — "
            f"Figma 페이지 {figma_data.get('page_count')}개, "
            f"Notion 문서: '{notion_data.get('title')}'"
        ),
    }


@project_mcp.tool()
async def sync_figma_components_to_notion(
    figma_file_key: str,
    notion_database_id: str,
) -> dict:
    """Figma 컴포넌트 목록을 읽어 Notion 데이터베이스에 동기화합니다.
    데이터베이스에 Name(title) 속성이 필요합니다.

    Args:
        figma_file_key: Figma 파일 키 또는 Figma URL
        notion_database_id: 컴포넌트를 저장할 Notion 데이터베이스 ID
    """
    if "figma.com" in figma_file_key:
        parsed = parse_figma_url(figma_file_key)
        figma_file_key = parsed.get("file_key") or figma_file_key

    result = await _figma.get_file_components(figma_file_key)
    components = result.get("components", [])

    created: list[str] = []
    errors: list[dict[str, Any]] = []

    for comp in components:
        properties = {
            "Name": {"title": [{"type": "text", "text": {"content": comp.get("name", "")}}]}
        }
        try:
            await _notion.create_database_page(notion_database_id, properties)
            created.append(comp.get("name", ""))
        except httpx.HTTPStatusError as exc:
            errors.append({"component": comp.get("name"), "error": str(exc)})

    return {
        "total_components": len(components),
        "created_count": len(created),
        "error_count": len(errors),
        "created": created,
        "errors": errors,
    }


@project_mcp.tool()
async def get_design_doc_status(
    figma_file_key: str,
    notion_database_id: str,
    status_property: str = "Status",
) -> dict:
    """Notion DB에서 작업 현황을 집계하고, Figma 파일 최신 수정일과 함께 반환합니다.

    Args:
        figma_file_key: Figma 파일 키 또는 Figma URL
        notion_database_id: 작업 목록이 있는 Notion 데이터베이스 ID
        status_property: 상태 속성 이름 (기본값: Status)
    """
    if "figma.com" in figma_file_key:
        parsed = parse_figma_url(figma_file_key)
        figma_file_key = parsed.get("file_key") or figma_file_key

    figma_data, notion_data = await asyncio.gather(
        _figma.get_file(figma_file_key),
        _notion.query_database_raw(notion_database_id, {"page_size": 100}),
    )

    status_counts: dict[str, int] = {}
    items: list[dict[str, Any]] = []

    for page in notion_data.get("results", []):
        summary = _summarize_page(page)
        props = page.get("properties", {})
        status_prop = props.get(status_property, {})
        status = (
            status_prop.get("select", {}).get("name")
            or status_prop.get("status", {}).get("name")
            or "Unknown"
        )
        status_counts[status] = status_counts.get(status, 0) + 1
        items.append({"title": summary["title"], "status": status})

    return {
        "figma": {
            "file_name": figma_data.get("name"),
            "last_modified": figma_data.get("last_modified"),
        },
        "notion": {
            "total_items": len(items),
            "status_summary": status_counts,
            "items": items,
        },
    }
