from __future__ import annotations

import json
from typing import Any

from fastmcp import FastMCP

from src.services.figma_draw import (
    FigmaDrawService,
    build_dashboard_page,
    build_login_page,
    build_profile_page,
)

draw_mcp = FastMCP("Figma Draw MCP")

_svc = FigmaDrawService()

_HOW_TO_RUN = (
    "Figma 실행 → 상단 메뉴 Plugins → Development → Open Console → "
    "아래 plugin_script 내용을 붙여넣고 Enter"
)


# ── 자유 형식 디자인 ────────────────────────────────────────────────────────────


@draw_mcp.tool()
async def draw_design(spec_json: str, frame_name: str = "Generated Design") -> dict:
    """JSON 명세를 받아 Figma에 디자인을 그리는 플러그인 스크립트를 생성합니다.

    Claude가 사용자의 디자인 의도를 해석하여 spec_json을 구성한 뒤 이 도구를 호출하세요.

    Args:
        spec_json: 디자인 명세 JSON 문자열. 형식:
            {
              "width": 375, "height": 812,
              "background": "#FFFFFF",
              "layout": "vertical",        // "vertical" | "horizontal" | "none"
              "align": "center",           // "center" | "start" | "end"
              "cross_align": "center",
              "padding": [24, 20],         // [세로, 가로] 또는 [top, right, bottom, left]
              "gap": 16,
              "children": [
                { "type": "text", "content": "제목", "size": 24,
                  "font_style": "Bold", "color": "#1A1A1A" },
                { "type": "button", "label": "확인", "fill": "#007AFF",
                  "text_color": "#FFFFFF", "radius": 8 },
                { "type": "input", "placeholder": "이메일 입력" },
                { "type": "image", "width": 335, "height": 180, "label": "썸네일" },
                { "type": "divider" },
                { "type": "rect", "width": 80, "height": 80,
                  "fill": "#E0E0E0", "radius": 40 },
                { "type": "card", "children": [...] },
                { "type": "frame", "layout": "horizontal", "children": [...] }
              ]
            }
        frame_name: Figma에 생성될 프레임 이름
    """
    spec: dict[str, Any] = json.loads(spec_json)
    script = _svc.generate_plugin_script(spec, frame_name)
    return {
        "frame_name": frame_name,
        "plugin_script": script,
        "how_to_run": _HOW_TO_RUN,
    }


# ── 컴포넌트 단위 ────────────────────────────────────────────────────────────────


@draw_mcp.tool()
async def draw_button(
    label: str = "버튼",
    variant: str = "primary",
    width: int = 335,
    height: int = 48,
    radius: int = 8,
) -> dict:
    """버튼 컴포넌트를 Figma에 그리는 플러그인 스크립트를 생성합니다.

    Args:
        label: 버튼 텍스트
        variant: 버튼 스타일 (primary | secondary | danger | outline)
        width: 버튼 너비 (px)
        height: 버튼 높이 (px)
        radius: 모서리 반지름 (px)
    """
    spec = _svc.preset_button(label, variant, width, height, radius)
    script = _svc.generate_plugin_script(spec, f"Button / {label}")
    return {
        "component": "Button",
        "variant": variant,
        "plugin_script": script,
        "how_to_run": _HOW_TO_RUN,
    }


@draw_mcp.tool()
async def draw_card(
    title: str = "카드 제목",
    description: str = "카드 설명 텍스트입니다.",
    width: int = 335,
    show_image: bool = False,
) -> dict:
    """카드 컴포넌트를 Figma에 그리는 플러그인 스크립트를 생성합니다.

    Args:
        title: 카드 제목
        description: 카드 설명 텍스트
        width: 카드 너비 (px)
        show_image: 썸네일 이미지 영역 포함 여부
    """
    card_spec = _svc.preset_card(title, description, width, show_image)
    wrapper_spec: dict[str, Any] = {
        "width": width + 40,
        "height": card_spec["height"] + 40,
        "background": "#F5F5F5",
        "layout": "vertical",
        "align": "center",
        "cross_align": "center",
        "padding": [20, 20],
        "children": [card_spec],
    }
    script = _svc.generate_plugin_script(wrapper_spec, f"Card / {title}")
    return {
        "component": "Card",
        "plugin_script": script,
        "how_to_run": _HOW_TO_RUN,
    }


@draw_mcp.tool()
async def draw_navbar(
    title: str = "타이틀",
    show_back_button: bool = True,
    width: int = 375,
) -> dict:
    """내비게이션 바를 Figma에 그리는 플러그인 스크립트를 생성합니다.

    Args:
        title: 네비게이션 바 제목
        show_back_button: 뒤로가기 버튼 표시 여부
        width: 화면 너비 (px)
    """
    spec = _svc.preset_navbar(title, width, show_back_button)
    script = _svc.generate_plugin_script(spec, f"Navbar / {title}")
    return {
        "component": "Navbar",
        "plugin_script": script,
        "how_to_run": _HOW_TO_RUN,
    }


# ── 페이지 레이아웃 ──────────────────────────────────────────────────────────────


@draw_mcp.tool()
async def draw_login_page(
    title: str = "로그인",
    subtitle: str = "",
    button_label: str = "로그인",
    show_social_login: bool = False,
    width: int = 375,
    height: int = 812,
) -> dict:
    """로그인 페이지 레이아웃을 Figma에 그리는 플러그인 스크립트를 생성합니다.

    Args:
        title: 페이지 제목
        subtitle: 부제목 (빈 문자열이면 생략)
        button_label: 로그인 버튼 텍스트
        show_social_login: 소셜 로그인 버튼 표시 여부
        width: 화면 너비 (px)
        height: 화면 높이 (px)
    """
    spec = build_login_page(title, subtitle, True, button_label, show_social_login, width, height)
    script = _svc.generate_plugin_script(spec, f"Login Page / {title}")
    return {
        "page": "Login",
        "plugin_script": script,
        "how_to_run": _HOW_TO_RUN,
    }


@draw_mcp.tool()
async def draw_dashboard_page(
    title: str = "대시보드",
    card_count: int = 3,
    width: int = 375,
    height: int = 812,
) -> dict:
    """대시보드 페이지 레이아웃을 Figma에 그리는 플러그인 스크립트를 생성합니다.

    Args:
        title: 페이지 제목
        card_count: 콘텐츠 카드 개수
        width: 화면 너비 (px)
        height: 화면 높이 (px)
    """
    spec = build_dashboard_page(title, card_count, width, height)
    script = _svc.generate_plugin_script(spec, f"Dashboard / {title}")
    return {
        "page": "Dashboard",
        "plugin_script": script,
        "how_to_run": _HOW_TO_RUN,
    }


@draw_mcp.tool()
async def draw_profile_page(
    name: str = "홍길동",
    bio: str = "한 줄 소개",
    width: int = 375,
    height: int = 812,
) -> dict:
    """프로필 페이지 레이아웃을 Figma에 그리는 플러그인 스크립트를 생성합니다.

    Args:
        name: 사용자 이름
        bio: 한 줄 소개
        width: 화면 너비 (px)
        height: 화면 높이 (px)
    """
    spec = build_profile_page(name, bio, width, height)
    script = _svc.generate_plugin_script(spec, f"Profile / {name}")
    return {
        "page": "Profile",
        "plugin_script": script,
        "how_to_run": _HOW_TO_RUN,
    }


# ── 커스텀 페이지 (자유 섹션 구성) ──────────────────────────────────────────────


@draw_mcp.tool()
async def draw_custom_page(
    page_name: str,
    sections_json: str,
    width: int = 375,
    height: int = 812,
    background: str = "#FFFFFF",
) -> dict:
    """섹션 목록을 받아 커스텀 페이지를 Figma에 그리는 플러그인 스크립트를 생성합니다.

    Claude가 사용자 요구에 맞게 sections_json을 구성하여 호출하세요.

    Args:
        page_name: 페이지 이름
        sections_json: 섹션 배열 JSON 문자열 (draw_design의 children 형식과 동일)
        width: 화면 너비 (px)
        height: 화면 높이 (px)
        background: 배경 색상 hex
    """
    children: list[dict[str, Any]] = json.loads(sections_json)
    spec: dict[str, Any] = {
        "width": width,
        "height": height,
        "background": background,
        "layout": "vertical",
        "align": "start",
        "cross_align": "center",
        "padding": [0, 20],
        "gap": 0,
        "children": children,
    }
    script = _svc.generate_plugin_script(spec, page_name)
    return {
        "page": page_name,
        "plugin_script": script,
        "how_to_run": _HOW_TO_RUN,
    }


# ── 가이드 ───────────────────────────────────────────────────────────────────


@draw_mcp.tool()
async def get_draw_guide() -> dict:
    """Figma Draw MCP 사용 가이드와 지원 컴포넌트 목록을 반환합니다."""
    return {
        "how_to_run_script": {
            "step1": "Figma 데스크탑 앱 실행",
            "step2": "상단 메뉴 Plugins → Development → Open Console",
            "step3": "plugin_script 내용을 콘솔에 붙여넣기",
            "step4": "Enter 키를 눌러 실행",
        },
        "page_tools": [
            "draw_login_page — 로그인 페이지",
            "draw_dashboard_page — 대시보드 페이지",
            "draw_profile_page — 프로필 페이지",
            "draw_custom_page — 커스텀 페이지 (섹션 자유 구성)",
        ],
        "component_tools": [
            "draw_button — 버튼 (primary/secondary/danger/outline)",
            "draw_card — 카드 컴포넌트",
            "draw_navbar — 네비게이션 바",
        ],
        "free_form_tool": "draw_design — JSON 명세로 완전 자유 형식 디자인",
        "supported_child_types": [
            "text — 텍스트 노드",
            "button — 버튼",
            "input — 입력 필드",
            "card — 카드 (그림자 포함)",
            "image — 이미지 플레이스홀더",
            "divider — 구분선",
            "rect — 사각형",
            "frame — 중첩 프레임",
        ],
    }
