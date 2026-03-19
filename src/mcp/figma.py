from __future__ import annotations

from fastmcp import FastMCP

from src.core.config import get_settings
from src.services.figma import FigmaService, parse_figma_url

figma_mcp = FastMCP("Figma MCP")

_svc = FigmaService(get_settings().figma)


@figma_mcp.tool()
async def parse_url(figma_url: str) -> dict:
    """Figma URL에서 file_key와 node_id를 추출합니다.

    Args:
        figma_url: Figma 파일 URL (예: https://www.figma.com/design/abc123/FileName?node-id=1-2)
    """
    return parse_figma_url(figma_url)


@figma_mcp.tool()
async def get_me() -> dict:
    """현재 Figma 계정 정보와 소속 팀 목록을 가져옵니다."""
    return await _svc.get_recent_files()


@figma_mcp.tool()
async def get_file(file_key: str, depth: int = 2) -> dict:
    """Figma 파일의 전체 구조(페이지 목록, 수정일, 썸네일)를 가져옵니다.

    Args:
        file_key: Figma 파일 URL에서 추출한 파일 키 (예: abc123xyz)
        depth: 트리 탐색 깊이 (기본값 2, 페이지와 최상위 프레임까지)
    """
    return await _svc.get_file(file_key, depth=depth)


@figma_mcp.tool()
async def get_file_nodes(file_key: str, node_ids: str, depth: int | None = None) -> dict:
    """특정 노드(프레임, 컴포넌트 등)의 세부 정보를 가져옵니다.

    Args:
        file_key: Figma 파일 키
        node_ids: 쉼표로 구분된 노드 ID 목록 (예: 85:607)
        depth: 트리 탐색 깊이 (기본값 None=전체, 큰 노드는 2~3 권장)
    """
    return await _svc.get_file_nodes(file_key, node_ids, depth=depth)


@figma_mcp.tool()
async def get_file_components(file_key: str) -> dict:
    """파일에서 사용된 모든 컴포넌트 목록을 가져옵니다.

    Args:
        file_key: Figma 파일 키
    """
    return await _svc.get_file_components(file_key)


@figma_mcp.tool()
async def get_file_styles(file_key: str) -> dict:
    """파일에서 정의된 모든 스타일(색상, 텍스트, 효과 등)을 가져옵니다.

    Args:
        file_key: Figma 파일 키
    """
    return await _svc.get_file_styles(file_key)


@figma_mcp.tool()
async def get_image_urls(
    file_key: str,
    node_ids: str,
    scale: float = 1.0,
    format: str = "png",
) -> dict:
    """특정 노드의 렌더링 이미지 URL을 가져옵니다.

    Args:
        file_key: Figma 파일 키
        node_ids: 쉼표로 구분된 노드 ID 목록
        scale: 이미지 스케일 (0.01 ~ 4, 기본값 1.0)
        format: 이미지 포맷 (jpg, png, svg, pdf)
    """
    return await _svc.get_image_urls(file_key, node_ids, scale, fmt=format)


@figma_mcp.tool()
async def get_comments(file_key: str) -> dict:
    """파일의 모든 댓글을 가져옵니다.

    Args:
        file_key: Figma 파일 키
    """
    return await _svc.get_comments(file_key)


@figma_mcp.tool()
async def get_team_projects(team_id: str) -> dict:
    """팀의 모든 프로젝트 목록을 가져옵니다.

    Args:
        team_id: Figma 팀 ID
    """
    return await _svc.get_team_projects(team_id)


@figma_mcp.tool()
async def get_project_files(project_id: str) -> dict:
    """프로젝트의 모든 파일 목록을 가져옵니다.

    Args:
        project_id: Figma 프로젝트 ID
    """
    return await _svc.get_project_files(project_id)
