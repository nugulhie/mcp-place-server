from __future__ import annotations

from fastmcp import FastMCP

from src.core.config import get_settings
from src.services.notion import NotionService

notion_mcp = FastMCP("Notion MCP")

_svc = NotionService(get_settings().notion)


@notion_mcp.tool()
async def search_pages(query: str = "", filter_type: str = "page") -> dict:
    """Notion 워크스페이스에서 페이지 또는 데이터베이스를 검색합니다.

    Args:
        query: 검색 키워드 (빈 문자열이면 전체 목록)
        filter_type: 검색 대상 타입 (page 또는 database)
    """
    return await _svc.search(query, filter_type)


@notion_mcp.tool()
async def get_page(page_id: str) -> dict:
    """Notion 페이지의 메타데이터(제목, 속성 등)를 가져옵니다.

    Args:
        page_id: Notion 페이지 ID (하이픈 포함/미포함 모두 허용)
    """
    return await _svc.get_page(page_id)


@notion_mcp.tool()
async def get_page_content(page_id: str) -> dict:
    """Notion 페이지의 본문 블록을 모두 가져옵니다.

    Args:
        page_id: Notion 페이지 ID
    """
    return await _svc.get_page_content(page_id)


@notion_mcp.tool()
async def get_database(database_id: str) -> dict:
    """Notion 데이터베이스의 스키마(속성 정의)를 가져옵니다.

    Args:
        database_id: Notion 데이터베이스 ID
    """
    return await _svc.get_database(database_id)


@notion_mcp.tool()
async def query_database(
    database_id: str,
    filter_json: str = "",
    sorts_json: str = "",
    page_size: int = 20,
) -> dict:
    """Notion 데이터베이스를 필터/정렬 조건으로 쿼리합니다.

    Args:
        database_id: Notion 데이터베이스 ID
        filter_json: Notion 필터 조건 JSON 문자열 (선택)
        sorts_json: 정렬 조건 JSON 문자열 (선택)
        page_size: 최대 반환 항목 수 (기본 20, 최대 100)
    """
    return await _svc.query_database(database_id, filter_json, sorts_json, page_size)


@notion_mcp.tool()
async def create_page(parent_page_id: str, title: str, content: str = "") -> dict:
    """Notion에 새 페이지를 생성합니다.

    Args:
        parent_page_id: 부모 페이지 ID
        title: 새 페이지 제목
        content: 첫 번째 단락 내용 (선택)
    """
    return await _svc.create_page(parent_page_id, title, content)


@notion_mcp.tool()
async def update_page_title(page_id: str, new_title: str) -> dict:
    """Notion 페이지의 제목을 업데이트합니다.

    Args:
        page_id: 업데이트할 페이지 ID
        new_title: 새 제목
    """
    return await _svc.update_page_title(page_id, new_title)
