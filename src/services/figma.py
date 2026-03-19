from __future__ import annotations

import re
from typing import Any

from src.core.config import FigmaSettings
from src.core.http import figma_client


def _summarize_node(node: dict[str, Any]) -> dict[str, Any]:
    """노드 트리를 재귀적으로 요약하여 필요한 필드만 추출한다."""
    summary: dict[str, Any] = {
        "id": node.get("id"),
        "name": node.get("name"),
        "type": node.get("type"),
    }
    if node.get("characters"):
        summary["characters"] = node["characters"]
    if node.get("absoluteBoundingBox"):
        box = node["absoluteBoundingBox"]
        summary["bounds"] = {
            "x": box.get("x"),
            "y": box.get("y"),
            "width": box.get("width"),
            "height": box.get("height"),
        }
    children = node.get("children")
    if children:
        summary["children"] = [_summarize_node(c) for c in children]
    return summary


_FIGMA_URL_RE = re.compile(
    r"figma\.com/"
    r"(?:design|file|board)"
    r"/(?:(?P<branch>[^/]+)/branch/)?(?P<file_key>[a-zA-Z0-9]+)"
    r"(?:/[^?]*)?"
    r"(?:\?.*?node-id=(?P<node_id>[0-9]+-[0-9]+))?"
)


def parse_figma_url(url: str) -> dict[str, str | None]:
    """Figma URL에서 file_key와 node_id를 추출한다."""
    m = _FIGMA_URL_RE.search(url)
    if not m:
        return {"error": "유효한 Figma URL이 아닙니다.", "file_key": None, "node_id": None}
    file_key = m.group("branch") or m.group("file_key")
    raw_node = m.group("node_id")
    node_id = raw_node.replace("-", ":") if raw_node else None
    return {"file_key": file_key, "node_id": node_id}


class FigmaService:
    """Figma REST API 호출을 담당하는 서비스 레이어."""

    def __init__(self, settings: FigmaSettings) -> None:
        self._settings = settings

    # ── 내 정보 / 최근 파일 ────────────────────────────────────────────────

    async def get_me(self) -> dict[str, Any]:
        """현재 인증된 사용자 정보를 반환한다."""
        async with figma_client(self._settings.access_token) as client:
            resp = await client.get(f"{self._settings.base_url}/me")
            resp.raise_for_status()
            data = resp.json()
        return {
            "id": data.get("id"),
            "handle": data.get("handle"),
            "email": data.get("email"),
            "img_url": data.get("img_url"),
        }

    async def get_recent_files(self) -> dict[str, Any]:
        """현재 사용자의 최근 파일 목록을 반환한다."""
        async with figma_client(self._settings.access_token) as client:
            # /v1/me 에서 팀 목록 → 각 팀의 프로젝트 → 파일
            # 대신 간단하게 /v1/me로 사용자 확인 후 팀 프로젝트를 가져온다
            resp = await client.get(f"{self._settings.base_url}/me")
            resp.raise_for_status()
            me = resp.json()

        teams = me.get("teams", [])
        return {
            "user": me.get("handle"),
            "teams": [{"id": t.get("id"), "name": t.get("name")} for t in teams],
        }

    # ── 파일 ────────────────────────────────────────────────────────────────

    async def get_file(self, file_key: str, depth: int = 2) -> dict[str, Any]:
        async with figma_client(self._settings.access_token) as client:
            resp = await client.get(
                f"{self._settings.base_url}/files/{file_key}",
                params={"depth": depth},
            )
            resp.raise_for_status()
            data = resp.json()

        pages = data.get("document", {}).get("children", [])
        return {
            "name": data.get("name"),
            "last_modified": data.get("lastModified"),
            "thumbnail_url": data.get("thumbnailUrl"),
            "page_count": len(pages),
            "pages": [
                {
                    "id": p["id"],
                    "name": p["name"],
                    "children": [
                        {"id": c["id"], "name": c["name"], "type": c.get("type")}
                        for c in p.get("children", [])
                    ],
                }
                for p in pages
            ],
        }

    async def get_file_nodes(
        self, file_key: str, node_ids: str, depth: int | None = None
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"ids": node_ids}
        if depth is not None:
            params["depth"] = depth
        async with figma_client(self._settings.access_token) as client:
            resp = await client.get(
                f"{self._settings.base_url}/files/{file_key}/nodes",
                params=params,
            )
            resp.raise_for_status()
            data = resp.json()

        nodes = data.get("nodes", {})
        result: dict[str, Any] = {}
        for node_id, node_data in nodes.items():
            doc = node_data.get("document", {})
            result[node_id] = _summarize_node(doc)
        return {"nodes": result}

    async def get_file_components(self, file_key: str) -> dict[str, Any]:
        async with figma_client(self._settings.access_token) as client:
            resp = await client.get(f"{self._settings.base_url}/files/{file_key}/components")
            resp.raise_for_status()
            components = resp.json().get("meta", {}).get("components", [])

        return {
            "count": len(components),
            "components": [
                {
                    "key": c.get("key"),
                    "name": c.get("name"),
                    "description": c.get("description"),
                    "node_id": c.get("node_id"),
                }
                for c in components
            ],
        }

    async def get_file_styles(self, file_key: str) -> dict[str, Any]:
        async with figma_client(self._settings.access_token) as client:
            resp = await client.get(f"{self._settings.base_url}/files/{file_key}/styles")
            resp.raise_for_status()
            styles = resp.json().get("meta", {}).get("styles", [])

        return {
            "count": len(styles),
            "styles": [
                {
                    "key": s.get("key"),
                    "name": s.get("name"),
                    "style_type": s.get("style_type"),
                    "description": s.get("description"),
                }
                for s in styles
            ],
        }

    # ── 이미지 ──────────────────────────────────────────────────────────────

    async def get_image_urls(
        self,
        file_key: str,
        node_ids: str,
        scale: float = 1.0,
        fmt: str = "png",
    ) -> dict[str, Any]:
        async with figma_client(self._settings.access_token) as client:
            resp = await client.get(
                f"{self._settings.base_url}/images/{file_key}",
                params={"ids": node_ids, "scale": scale, "format": fmt},
            )
            resp.raise_for_status()
            return resp.json()

    # ── 댓글 ────────────────────────────────────────────────────────────────

    async def get_comments(self, file_key: str) -> dict[str, Any]:
        async with figma_client(self._settings.access_token) as client:
            resp = await client.get(f"{self._settings.base_url}/files/{file_key}/comments")
            resp.raise_for_status()
            comments = resp.json().get("comments", [])

        return {
            "count": len(comments),
            "comments": [
                {
                    "id": c.get("id"),
                    "message": c.get("message"),
                    "created_at": c.get("created_at"),
                    "user": c.get("user", {}).get("handle"),
                    "resolved_at": c.get("resolved_at"),
                }
                for c in comments
            ],
        }

    # ── 팀 / 프로젝트 ────────────────────────────────────────────────────────

    async def get_team_projects(self, team_id: str) -> dict[str, Any]:
        async with figma_client(self._settings.access_token) as client:
            resp = await client.get(f"{self._settings.base_url}/teams/{team_id}/projects")
            resp.raise_for_status()
            projects = resp.json().get("projects", [])

        return {
            "count": len(projects),
            "projects": [{"id": p.get("id"), "name": p.get("name")} for p in projects],
        }

    async def get_project_files(self, project_id: str) -> dict[str, Any]:
        async with figma_client(self._settings.access_token) as client:
            resp = await client.get(f"{self._settings.base_url}/projects/{project_id}/files")
            resp.raise_for_status()
            files = resp.json().get("files", [])

        return {
            "count": len(files),
            "files": [
                {
                    "key": f.get("key"),
                    "name": f.get("name"),
                    "thumbnail_url": f.get("thumbnail_url"),
                    "last_modified": f.get("last_modified"),
                }
                for f in files
            ],
        }
