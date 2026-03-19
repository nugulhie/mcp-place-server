from __future__ import annotations

from fastmcp import FastMCP

from src.core.config import get_settings
from src.services.asana import AsanaService

asana_mcp = FastMCP("Asana MCP")

_svc = AsanaService(get_settings().asana)


@asana_mcp.tool()
async def get_workspaces() -> dict:
    """Asana 워크스페이스 목록을 가져옵니다."""
    return await _svc.get_workspaces()


@asana_mcp.tool()
async def get_projects(workspace_gid: str) -> dict:
    """워크스페이스 내 프로젝트 목록을 가져옵니다.

    Args:
        workspace_gid: Asana 워크스페이스 GID
    """
    return await _svc.get_projects(workspace_gid)


@asana_mcp.tool()
async def get_project(project_gid: str) -> dict:
    """프로젝트 상세 정보를 가져옵니다.

    Args:
        project_gid: Asana 프로젝트 GID
    """
    return await _svc.get_project(project_gid)


@asana_mcp.tool()
async def get_project_sections(project_gid: str) -> dict:
    """프로젝트의 섹션(보드 컬럼) 목록을 가져옵니다. 태스크 상태 이동 시 섹션 GID가 필요합니다.

    Args:
        project_gid: Asana 프로젝트 GID
    """
    return await _svc.get_project_sections(project_gid)


@asana_mcp.tool()
async def get_tasks(project_gid: str, section_gid: str = "") -> dict:
    """프로젝트 또는 특정 섹션의 태스크 목록을 가져옵니다.

    Args:
        project_gid: Asana 프로젝트 GID
        section_gid: 섹션 GID (선택, 빈 문자열이면 전체 태스크)
    """
    return await _svc.get_tasks(project_gid, section_gid)


@asana_mcp.tool()
async def get_task(task_gid: str) -> dict:
    """태스크 상세 정보를 가져옵니다.

    Args:
        task_gid: Asana 태스크 GID
    """
    return await _svc.get_task(task_gid)


@asana_mcp.tool()
async def create_task(
    project_gid: str,
    name: str,
    notes: str = "",
    assignee: str = "",
    due_on: str = "",
    section_gid: str = "",
) -> dict:
    """프로젝트에 새 태스크(카드)를 생성합니다.

    Args:
        project_gid: 태스크를 추가할 프로젝트 GID
        name: 태스크 이름
        notes: 태스크 설명 (선택)
        assignee: 담당자 GID 또는 이메일 (선택)
        due_on: 마감일 YYYY-MM-DD (선택)
        section_gid: 태스크를 배치할 섹션 GID (선택, 보드뷰에서 컬럼 지정)
    """
    return await _svc.create_task(project_gid, name, notes, assignee, due_on, section_gid)


@asana_mcp.tool()
async def update_task(
    task_gid: str,
    name: str = "",
    notes: str = "",
    assignee: str = "",
    due_on: str = "",
    completed: bool | None = None,
) -> dict:
    """태스크 정보를 업데이트합니다.

    Args:
        task_gid: 업데이트할 태스크 GID
        name: 새 이름 (선택)
        notes: 새 설명 (선택)
        assignee: 새 담당자 GID 또는 이메일 (선택)
        due_on: 새 마감일 YYYY-MM-DD (선택)
        completed: 완료 여부 (선택)
    """
    return await _svc.update_task(task_gid, name, notes, assignee, due_on, completed)


@asana_mcp.tool()
async def move_task_to_section(task_gid: str, section_gid: str) -> dict:
    """태스크를 다른 섹션(상태 컬럼)으로 이동합니다. 보드뷰에서 상태 변경에 해당합니다.

    Args:
        task_gid: 이동할 태스크 GID
        section_gid: 대상 섹션 GID (get_project_sections로 확인 가능)
    """
    return await _svc.move_task_to_section(task_gid, section_gid)


@asana_mcp.tool()
async def assign_task(task_gid: str, assignee: str) -> dict:
    """태스크 담당자를 지정/변경합니다.

    Args:
        task_gid: 태스크 GID
        assignee: 담당자 GID 또는 이메일
    """
    return await _svc.assign_task(task_gid, assignee)


@asana_mcp.tool()
async def get_users(workspace_gid: str) -> dict:
    """워크스페이스의 사용자(멤버) 목록을 가져옵니다. 담당자 지정 시 GID를 확인할 수 있습니다.

    Args:
        workspace_gid: Asana 워크스페이스 GID
    """
    return await _svc.get_users(workspace_gid)
