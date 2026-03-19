from __future__ import annotations

from typing import Any

from src.core.config import AsanaSettings
from src.core.http import asana_client


class AsanaService:
    """Asana REST API 호출을 담당하는 서비스 레이어."""

    def __init__(self, settings: AsanaSettings) -> None:
        self._settings = settings

    # ── 워크스페이스 ──────────────────────────────────────────────────────────

    async def get_workspaces(self) -> dict[str, Any]:
        """사용자의 워크스페이스 목록을 반환한다."""
        async with asana_client(self._settings.access_token) as client:
            resp = await client.get(f"{self._settings.base_url}/workspaces")
            resp.raise_for_status()
            data = resp.json().get("data", [])

        return {
            "count": len(data),
            "workspaces": [{"gid": w["gid"], "name": w["name"]} for w in data],
        }

    # ── 프로젝트 ──────────────────────────────────────────────────────────────

    async def get_projects(self, workspace_gid: str) -> dict[str, Any]:
        """워크스페이스 내 프로젝트 목록을 반환한다."""
        async with asana_client(self._settings.access_token) as client:
            resp = await client.get(
                f"{self._settings.base_url}/projects",
                params={"workspace": workspace_gid, "opt_fields": "name,color,archived"},
            )
            resp.raise_for_status()
            data = resp.json().get("data", [])

        return {
            "count": len(data),
            "projects": [
                {"gid": p["gid"], "name": p["name"], "archived": p.get("archived", False)}
                for p in data
            ],
        }

    async def get_project(self, project_gid: str) -> dict[str, Any]:
        """프로젝트 상세 정보를 반환한다."""
        async with asana_client(self._settings.access_token) as client:
            resp = await client.get(
                f"{self._settings.base_url}/projects/{project_gid}",
                params={"opt_fields": "name,notes,color,archived,created_at,modified_at,owner"},
            )
            resp.raise_for_status()
            data = resp.json().get("data", {})

        return {
            "gid": data.get("gid"),
            "name": data.get("name"),
            "notes": data.get("notes"),
            "archived": data.get("archived"),
            "created_at": data.get("created_at"),
            "modified_at": data.get("modified_at"),
            "owner": data.get("owner", {}).get("name"),
        }

    async def get_project_sections(self, project_gid: str) -> dict[str, Any]:
        """프로젝트의 섹션(컬럼) 목록을 반환한다."""
        async with asana_client(self._settings.access_token) as client:
            resp = await client.get(
                f"{self._settings.base_url}/projects/{project_gid}/sections",
            )
            resp.raise_for_status()
            data = resp.json().get("data", [])

        return {
            "count": len(data),
            "sections": [{"gid": s["gid"], "name": s["name"]} for s in data],
        }

    # ── 태스크 ────────────────────────────────────────────────────────────────

    async def get_tasks(self, project_gid: str, section_gid: str = "") -> dict[str, Any]:
        """프로젝트 또는 섹션의 태스크 목록을 반환한다."""
        params: dict[str, Any] = {
            "opt_fields": "name,assignee,assignee.name,completed,due_on,"
            "memberships.section.name,custom_fields",
        }
        if section_gid:
            params["section"] = section_gid
        else:
            params["project"] = project_gid

        async with asana_client(self._settings.access_token) as client:
            resp = await client.get(f"{self._settings.base_url}/tasks", params=params)
            resp.raise_for_status()
            data = resp.json().get("data", [])

        return {
            "count": len(data),
            "tasks": [_summarize_task(t) for t in data],
        }

    async def get_task(self, task_gid: str) -> dict[str, Any]:
        """태스크 상세 정보를 반환한다."""
        async with asana_client(self._settings.access_token) as client:
            resp = await client.get(
                f"{self._settings.base_url}/tasks/{task_gid}",
                params={
                    "opt_fields": "name,notes,assignee,assignee.name,completed,"
                    "due_on,due_at,created_at,modified_at,tags.name,"
                    "memberships.section.name,custom_fields,parent.name"
                },
            )
            resp.raise_for_status()
            data = resp.json().get("data", {})

        return _summarize_task(data, detail=True)

    async def create_task(
        self,
        project_gid: str,
        name: str,
        notes: str = "",
        assignee: str = "",
        due_on: str = "",
        section_gid: str = "",
    ) -> dict[str, Any]:
        """프로젝트에 새 태스크를 생성한다."""
        payload: dict[str, Any] = {
            "data": {
                "name": name,
                "projects": [project_gid],
            }
        }
        if notes:
            payload["data"]["notes"] = notes
        if assignee:
            payload["data"]["assignee"] = assignee
        if due_on:
            payload["data"]["due_on"] = due_on

        async with asana_client(self._settings.access_token) as client:
            resp = await client.post(f"{self._settings.base_url}/tasks", json=payload)
            resp.raise_for_status()
            data = resp.json().get("data", {})

            # 섹션 지정이 있으면 이동
            if section_gid:
                await client.post(
                    f"{self._settings.base_url}/sections/{section_gid}/addTask",
                    json={"data": {"task": data["gid"]}},
                )

        return {"gid": data.get("gid"), "name": data.get("name"), "url": _task_url(data)}

    async def update_task(
        self,
        task_gid: str,
        name: str = "",
        notes: str = "",
        assignee: str = "",
        due_on: str = "",
        completed: bool | None = None,
    ) -> dict[str, Any]:
        """태스크 필드를 업데이트한다."""
        fields: dict[str, Any] = {}
        if name:
            fields["name"] = name
        if notes:
            fields["notes"] = notes
        if assignee:
            fields["assignee"] = assignee
        if due_on:
            fields["due_on"] = due_on
        if completed is not None:
            fields["completed"] = completed

        if not fields:
            return {"error": "변경할 필드를 하나 이상 지정해주세요."}

        async with asana_client(self._settings.access_token) as client:
            resp = await client.put(
                f"{self._settings.base_url}/tasks/{task_gid}",
                json={"data": fields},
            )
            resp.raise_for_status()
            data = resp.json().get("data", {})

        return _summarize_task(data)

    async def move_task_to_section(self, task_gid: str, section_gid: str) -> dict[str, Any]:
        """태스크를 다른 섹션(상태 컬럼)으로 이동한다."""
        async with asana_client(self._settings.access_token) as client:
            resp = await client.post(
                f"{self._settings.base_url}/sections/{section_gid}/addTask",
                json={"data": {"task": task_gid}},
            )
            resp.raise_for_status()

        return {"task_gid": task_gid, "moved_to_section": section_gid, "success": True}

    async def assign_task(self, task_gid: str, assignee: str) -> dict[str, Any]:
        """태스크 담당자를 변경한다. assignee는 사용자 GID 또는 이메일."""
        return await self.update_task(task_gid, assignee=assignee)

    # ── 사용자 ────────────────────────────────────────────────────────────────

    async def get_users(self, workspace_gid: str) -> dict[str, Any]:
        """워크스페이스의 사용자 목록을 반환한다."""
        async with asana_client(self._settings.access_token) as client:
            resp = await client.get(
                f"{self._settings.base_url}/workspaces/{workspace_gid}/users",
                params={"opt_fields": "name,email"},
            )
            resp.raise_for_status()
            data = resp.json().get("data", [])

        return {
            "count": len(data),
            "users": [
                {"gid": u["gid"], "name": u.get("name"), "email": u.get("email")} for u in data
            ],
        }


# ── 헬퍼 ────────────────────────────────────────────────────────────────────


def _task_url(task: dict[str, Any]) -> str:
    gid = task.get("gid", "")
    return f"https://app.asana.com/0/0/{gid}" if gid else ""


def _summarize_task(task: dict[str, Any], detail: bool = False) -> dict[str, Any]:
    """태스크 데이터를 요약한다."""
    assignee = task.get("assignee")
    sections = [
        m.get("section", {}).get("name") for m in task.get("memberships", []) if m.get("section")
    ]

    summary: dict[str, Any] = {
        "gid": task.get("gid"),
        "name": task.get("name"),
        "assignee": assignee.get("name") if isinstance(assignee, dict) else assignee,
        "completed": task.get("completed"),
        "due_on": task.get("due_on"),
        "section": sections[0] if sections else None,
        "url": _task_url(task),
    }

    if detail:
        summary["notes"] = task.get("notes")
        summary["created_at"] = task.get("created_at")
        summary["modified_at"] = task.get("modified_at")
        tags = [t.get("name") for t in task.get("tags", [])]
        if tags:
            summary["tags"] = tags

    return summary
