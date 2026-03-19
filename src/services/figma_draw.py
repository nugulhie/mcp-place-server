from __future__ import annotations

import json
from typing import Any

# ── 색상 유틸 ──────────────────────────────────────────────────────────────────


def _hex_to_rgb(hex_color: str) -> dict[str, float]:
    """#RRGGBB 또는 #RGB → Figma normalized RGB (0~1)."""
    hex_color = hex_color.strip("#")
    if len(hex_color) == 3:
        hex_color = "".join(c * 2 for c in hex_color)
    r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    return {"r": round(r / 255, 4), "g": round(g / 255, 4), "b": round(b / 255, 4)}


def _color_fill(hex_color: str, opacity: float = 1.0) -> str:
    """Figma solid fill 객체 JS 문자열을 반환합니다."""
    rgb = _hex_to_rgb(hex_color)
    return (
        f"{{ type: 'SOLID', color: {{ r: {rgb['r']}, g: {rgb['g']}, b: {rgb['b']} }}"
        + (f", opacity: {opacity}" if opacity < 1.0 else "")
        + " }"
    )


def _color_stroke(hex_color: str, weight: int = 1) -> str:
    rgb = _hex_to_rgb(hex_color)
    return f"{{ type: 'SOLID', color: {{ r: {rgb['r']}, g: {rgb['g']}, b: {rgb['b']} }} }}"


# ── 노드 빌더 ──────────────────────────────────────────────────────────────────


def _frame_node(
    var: str,
    name: str,
    width: int | str,
    height: int | str,
    *,
    fill: str = "#FFFFFF",
    fill_opacity: float = 1.0,
    radius: int = 0,
    stroke: str = "",
    stroke_weight: int = 1,
    layout: str = "",  # "VERTICAL" | "HORIZONTAL" | ""
    align_items: str = "MIN",  # PRIMARY axis
    cross_align: str = "MIN",  # COUNTER axis
    padding: list[int] | None = None,
    gap: int = 0,
    clip: bool = False,
) -> str:
    p = padding or [0, 0, 0, 0]
    if len(p) == 2:
        p = [p[0], p[1], p[0], p[1]]

    w_expr = f"{width}" if isinstance(width, int) else f"/* {width} */"
    h_expr = f"{height}" if isinstance(height, int) else f"/* {height} */"

    lines = [
        f"const {var} = figma.createFrame();",
        f'{var}.name = "{name}";',
        f"{var}.resize({width}, {height});"
        if isinstance(width, int) and isinstance(height, int)
        else f"// resize: {w_expr} x {h_expr}",
        f"{var}.fills = [{_color_fill(fill, fill_opacity)}];",
    ]
    if radius:
        lines.append(f"{var}.cornerRadius = {radius};")
    if stroke:
        lines.append(f"{var}.strokes = [{_color_stroke(stroke)}];")
        lines.append(f"{var}.strokeWeight = {stroke_weight};")
    if layout:
        lines += [
            f'{var}.layoutMode = "{layout}";',
            f'{var}.primaryAxisAlignItems = "{align_items}";',
            f'{var}.counterAxisAlignItems = "{cross_align}";',
            f"{var}.paddingTop = {p[0]};",
            f"{var}.paddingRight = {p[1]};",
            f"{var}.paddingBottom = {p[2]};",
            f"{var}.paddingLeft = {p[3]};",
            f"{var}.itemSpacing = {gap};",
            f'{var}.primaryAxisSizingMode = "AUTO";',
        ]
    if clip:
        lines.append(f"{var}.clipsContent = true;")
    return "\n  ".join(lines)


def _text_node(
    var: str,
    content: str,
    *,
    font_family: str = "Inter",
    font_style: str = "Regular",
    font_size: int = 14,
    color: str = "#1A1A1A",
    align: str = "LEFT",
    line_height: int = 0,
) -> str:
    lines = [
        f"const {var} = figma.createText();",
        f'{var}.fontName = {{ family: "{font_family}", style: "{font_style}" }};',
        f"{var}.characters = {json.dumps(content)};",
        f"{var}.fontSize = {font_size};",
        f"{var}.fills = [{_color_fill(color)}];",
        f'{var}.textAlignHorizontal = "{align}";',
    ]
    if line_height:
        lines.append(f'{var}.lineHeight = {{ value: {line_height}, unit: "PIXELS" }};')
    return "\n  ".join(lines)


def _rect_node(
    var: str,
    name: str,
    width: int,
    height: int,
    *,
    fill: str = "#E0E0E0",
    radius: int = 0,
    stroke: str = "",
    stroke_weight: int = 1,
) -> str:
    lines = [
        f"const {var} = figma.createRectangle();",
        f'{var}.name = "{name}";',
        f"{var}.resize({width}, {height});",
        f"{var}.fills = [{_color_fill(fill)}];",
    ]
    if radius:
        lines.append(f"{var}.cornerRadius = {radius};")
    if stroke:
        lines.append(f"{var}.strokes = [{_color_stroke(stroke)}];")
        lines.append(f"{var}.strokeWeight = {stroke_weight};")
    return "\n  ".join(lines)


# ── 공통 컴포넌트 JS 조각 ────────────────────────────────────────────────────────


def _collect_fonts(nodes: list[dict[str, Any]]) -> set[tuple[str, str]]:
    """노드 트리에서 사용되는 폰트를 수집합니다."""
    fonts: set[tuple[str, str]] = set()

    def walk(node: dict[str, Any]) -> None:
        if node.get("type") in ("text", "button", "input", "label"):
            family = node.get("font_family", "Inter")
            style = node.get("font_style", "Regular")
            fonts.add((family, style))
            for extra in ("Bold", "Medium", "SemiBold"):
                fonts.add((family, extra))
        for child in node.get("children", []):
            walk(child)

    for n in nodes:
        walk(n)

    if not fonts:
        fonts = {("Inter", "Regular"), ("Inter", "Bold"), ("Inter", "Medium")}
    return fonts


# ── 메인 스크립트 생성기 ───────────────────────────────────────────────────────


class FigmaDrawService:
    """디자인 명세(JSON)를 Figma Plugin Script (JavaScript)로 변환합니다."""

    def generate_plugin_script(
        self,
        spec: dict[str, Any],
        frame_name: str = "Generated Design",
    ) -> str:
        """
        spec 형식:
        {
          "width": 375,
          "height": 812,
          "background": "#FFFFFF",
          "layout": "vertical",          // "vertical" | "horizontal" | "none"
          "padding": [24, 20],           // [세로, 가로] 또는 [top, right, bottom, left]
          "gap": 16,
          "align": "center",             // "center" | "start" | "end"
          "children": [...]
        }
        """
        fonts = _collect_fonts(spec.get("children", []))
        font_loads = "\n  ".join(
            f'figma.loadFontAsync({{ family: "{fam}", style: "{sty}" }}),'
            for fam, sty in sorted(fonts)
        )

        body = self._build_frame_script(spec, "rootFrame", frame_name, is_root=True)

        return f"""// ─────────────────────────────────────────────
// Figma Plugin Script — {frame_name}
// 사용법: Figma → Plugins → Development → Open Console → 붙여넣기 후 실행
// ─────────────────────────────────────────────
(async () => {{
  await Promise.all([
  {font_loads}
  ]);

  {body}

  figma.currentPage.appendChild(rootFrame);
  figma.viewport.scrollAndZoomIntoView([rootFrame]);
  figma.notify("✅ '{frame_name}' 디자인이 생성되었습니다!");
}})();"""

    # ── 내부 빌더 ──────────────────────────────────────────────────────────────

    def _build_frame_script(
        self,
        spec: dict[str, Any],
        var: str,
        name: str,
        is_root: bool = False,
    ) -> str:
        width = spec.get("width", 375)
        height = spec.get("height", 812)
        bg = spec.get("background", "#FFFFFF")
        layout_dir = spec.get("layout", "")
        gap = spec.get("gap", 0)
        padding = spec.get("padding", [0, 0])
        radius = spec.get("radius", 0)
        stroke = spec.get("stroke", "")
        opacity = spec.get("opacity", 1.0)
        clip = spec.get("clip", False)

        layout_map = {"vertical": "VERTICAL", "horizontal": "HORIZONTAL"}
        align_map = {
            "center": "CENTER",
            "end": "MAX",
            "start": "MIN",
            "space-between": "SPACE_BETWEEN",
        }

        figma_layout = layout_map.get(layout_dir, "")
        primary_align = align_map.get(spec.get("align", "start"), "MIN")
        cross_align = align_map.get(spec.get("cross_align", "start"), "MIN")

        lines = [
            _frame_node(
                var,
                name,
                width,
                height,
                fill=bg,
                fill_opacity=opacity,
                radius=radius,
                stroke=stroke,
                layout=figma_layout,
                align_items=primary_align,
                cross_align=cross_align,
                padding=padding if isinstance(padding, list) else [padding] * 4,
                gap=gap,
                clip=clip,
            )
        ]

        counter: dict[str, int] = {}
        for child in spec.get("children", []):
            child_var = self._next_var(child.get("type", "node"), counter)
            child_code = self._build_child(child, child_var)
            lines.append(child_code)
            lines.append(f"{var}.appendChild({child_var});")

        return "\n\n  ".join(lines)

    def _build_child(self, node: dict[str, Any], var: str) -> str:
        node_type = node.get("type", "rect")

        if node_type == "text":
            return _text_node(
                var,
                node.get("content", ""),
                font_family=node.get("font_family", "Inter"),
                font_style=node.get("font_style", "Regular"),
                font_size=node.get("size", 14),
                color=node.get("color", "#1A1A1A"),
                align=node.get("align", "LEFT").upper(),
                line_height=node.get("line_height", 0),
            )

        if node_type == "button":
            return self._button(var, node)

        if node_type == "input":
            return self._input_field(var, node)

        if node_type == "card":
            return self._card(var, node)

        if node_type == "image":
            return self._image_placeholder(var, node)

        if node_type == "divider":
            return _rect_node(
                var,
                node.get("name", "Divider"),
                node.get("width", 335),
                node.get("height", 1),
                fill=node.get("color", "#E0E0E0"),
            )

        if node_type in ("frame", "group"):
            return self._build_frame_script(node, var, node.get("name", "Frame"))

        # 기본: rectangle
        return _rect_node(
            var,
            node.get("name", "Rect"),
            node.get("width", 100),
            node.get("height", 100),
            fill=node.get("fill", "#E0E0E0"),
            radius=node.get("radius", 0),
            stroke=node.get("stroke", ""),
        )

    def _button(self, var: str, node: dict[str, Any]) -> str:
        label = node.get("label", "Button")
        width = node.get("width", 335)
        height = node.get("height", 48)
        fill = node.get("fill", "#007AFF")
        text_color = node.get("text_color", "#FFFFFF")
        radius = node.get("radius", 8)
        font_size = node.get("font_size", 16)
        font_style = node.get("font_style", "Medium")
        txt_var = f"{var}Text"

        return (
            _frame_node(
                var,
                node.get("name", "Button"),
                width,
                height,
                fill=fill,
                radius=radius,
                layout="HORIZONTAL",
                align_items="CENTER",
                cross_align="CENTER",
            )
            + "\n\n  "
            + _text_node(
                txt_var,
                label,
                font_style=font_style,
                font_size=font_size,
                color=text_color,
                align="CENTER",
            )
            + f"\n  {var}.appendChild({txt_var});"
        )

    def _input_field(self, var: str, node: dict[str, Any]) -> str:
        placeholder = node.get("placeholder", "입력하세요")
        width = node.get("width", 335)
        height = node.get("height", 48)
        bg = node.get("fill", "#F5F5F5")
        radius = node.get("radius", 8)
        stroke = node.get("stroke", "#E0E0E0")
        txt_var = f"{var}Placeholder"

        return (
            _frame_node(
                var,
                node.get("name", "Input"),
                width,
                height,
                fill=bg,
                radius=radius,
                stroke=stroke,
                layout="HORIZONTAL",
                align_items="MIN",
                cross_align="CENTER",
                padding=[0, 16, 0, 16],
            )
            + "\n\n  "
            + _text_node(
                txt_var,
                placeholder,
                font_size=14,
                color="#9E9E9E",
            )
            + f"\n  {var}.appendChild({txt_var});"
        )

    def _card(self, var: str, node: dict[str, Any]) -> str:
        width = node.get("width", 335)
        height = node.get("height", 120)
        bg = node.get("fill", "#FFFFFF")
        radius = node.get("radius", 12)

        gap = node.get("gap", 8)
        padding = node.get("padding", [16, 16])

        lines = [
            _frame_node(
                var,
                node.get("name", "Card"),
                width,
                height,
                fill=bg,
                radius=radius,
                stroke=node.get("stroke", "#F0F0F0"),
                layout="VERTICAL",
                align_items="MIN",
                cross_align="MIN",
                padding=padding if isinstance(padding, list) else [padding] * 4,
                gap=gap,
                clip=True,
            ),
            f'{var}.effects = [{{ type: "DROP_SHADOW", color: {{ r: 0, g: 0, b: 0, a: 0.08 }}, offset: {{ x: 0, y: 2 }}, radius: 8, spread: 0, visible: true, blendMode: "NORMAL" }}];',
        ]

        counter: dict[str, int] = {}
        for child in node.get("children", []):
            child_var = self._next_var(child.get("type", "node"), counter)
            lines.append(self._build_child(child, child_var))
            lines.append(f"{var}.appendChild({child_var});")

        return "\n\n  ".join(lines)

    def _image_placeholder(self, var: str, node: dict[str, Any]) -> str:
        width = node.get("width", 335)
        height = node.get("height", 180)
        label = node.get("label", "이미지")
        txt_var = f"{var}Label"

        return (
            _frame_node(
                var,
                node.get("name", "Image"),
                width,
                height,
                fill="#F0F0F0",
                layout="HORIZONTAL",
                align_items="CENTER",
                cross_align="CENTER",
            )
            + "\n\n  "
            + _text_node(
                txt_var,
                f"🖼 {label}",
                font_size=14,
                color="#9E9E9E",
                align="CENTER",
            )
            + f"\n  {var}.appendChild({txt_var});"
        )

    @staticmethod
    def _next_var(node_type: str, counter: dict[str, int]) -> str:
        counter[node_type] = counter.get(node_type, 0) + 1
        idx = counter[node_type]
        return f"{node_type}{idx}" if idx > 1 else node_type

    # ── 사전 정의 컴포넌트 ───────────────────────────────────────────────────────

    def preset_button(
        self,
        label: str = "버튼",
        variant: str = "primary",
        width: int = 335,
        height: int = 48,
        radius: int = 8,
    ) -> dict[str, Any]:
        fills = {
            "primary": ("#007AFF", "#FFFFFF"),
            "secondary": ("#F0F0F0", "#1A1A1A"),
            "danger": ("#FF3B30", "#FFFFFF"),
            "outline": ("#FFFFFF", "#007AFF"),
        }
        fill, text_color = fills.get(variant, ("#007AFF", "#FFFFFF"))
        spec: dict[str, Any] = {
            "width": width,
            "height": height,
            "background": fill,
            "layout": "horizontal",
            "align": "center",
            "cross_align": "center",
            "radius": radius,
            "children": [
                {
                    "type": "text",
                    "content": label,
                    "size": 16,
                    "font_style": "Medium",
                    "color": text_color,
                    "align": "CENTER",
                },
            ],
        }
        if variant == "outline":
            spec["stroke"] = "#007AFF"
        return spec

    def preset_navbar(
        self,
        title: str = "타이틀",
        width: int = 375,
        show_back: bool = True,
    ) -> dict[str, Any]:
        children: list[dict[str, Any]] = []
        if show_back:
            children.append(
                {
                    "type": "text",
                    "content": "←",
                    "size": 20,
                    "font_style": "Regular",
                    "color": "#007AFF",
                }
            )
        children.append(
            {
                "type": "text",
                "content": title,
                "size": 17,
                "font_style": "SemiBold",
                "color": "#1A1A1A",
                "align": "CENTER",
            }
        )
        return {
            "width": width,
            "height": 44,
            "background": "#FFFFFF",
            "layout": "horizontal",
            "align": "start",
            "cross_align": "center",
            "padding": [0, 16],
            "gap": 12,
            "stroke": "#E0E0E0",
            "children": children,
        }

    def preset_card(
        self,
        title: str = "제목",
        description: str = "설명 텍스트",
        width: int = 335,
        show_image: bool = False,
    ) -> dict[str, Any]:
        children: list[dict[str, Any]] = []
        if show_image:
            children.append({"type": "image", "width": width, "height": 160, "label": "썸네일"})
        children += [
            {
                "type": "text",
                "content": title,
                "size": 16,
                "font_style": "SemiBold",
                "color": "#1A1A1A",
            },
            {
                "type": "text",
                "content": description,
                "size": 13,
                "color": "#6E6E6E",
                "line_height": 20,
            },
        ]
        height = (160 if show_image else 0) + 32 + 20 + 13 + 8 + 16 * 2
        return {
            "type": "card",
            "width": width,
            "height": height,
            "gap": 8,
            "padding": [16, 16],
            "children": children,
        }


# ── 페이지 레이아웃 프리셋 ─────────────────────────────────────────────────────


def build_login_page(
    title: str = "로그인",
    subtitle: str = "",
    email_label: bool = True,
    button_label: str = "로그인",
    show_social: bool = False,
    width: int = 375,
    height: int = 812,
) -> dict[str, Any]:
    children: list[dict[str, Any]] = [
        {"type": "text", "content": title, "size": 28, "font_style": "Bold", "color": "#1A1A1A"},
    ]
    if subtitle:
        children.append({"type": "text", "content": subtitle, "size": 14, "color": "#6E6E6E"})
    children += [
        {"type": "input", "placeholder": "이메일", "name": "Email Input"},
        {"type": "input", "placeholder": "비밀번호", "name": "Password Input"},
        {"type": "button", "label": button_label, "name": "Login Button"},
    ]
    if show_social:
        children += [
            {"type": "divider", "width": 335, "height": 1},
            {
                "type": "button",
                "label": "Google로 계속하기",
                "fill": "#FFFFFF",
                "text_color": "#1A1A1A",
                "stroke": "#E0E0E0",
                "name": "Google Button",
            },
        ]
    return {
        "width": width,
        "height": height,
        "background": "#FFFFFF",
        "layout": "vertical",
        "align": "center",
        "cross_align": "center",
        "padding": [60, 20],
        "gap": 16,
        "children": children,
    }


def build_dashboard_page(
    title: str = "대시보드",
    card_count: int = 3,
    width: int = 375,
    height: int = 812,
) -> dict[str, Any]:
    children: list[dict[str, Any]] = [
        {
            "type": "frame",
            "name": "Navbar",
            "width": 375,
            "height": 44,
            "background": "#FFFFFF",
            "stroke": "#E0E0E0",
            "layout": "horizontal",
            "align": "start",
            "cross_align": "center",
            "padding": [0, 16],
            "gap": 8,
            "children": [
                {
                    "type": "text",
                    "content": title,
                    "size": 17,
                    "font_style": "SemiBold",
                    "color": "#1A1A1A",
                },
            ],
        },
    ]
    for i in range(1, card_count + 1):
        children.append(
            {
                "type": "card",
                "name": f"Card {i}",
                "width": 335,
                "height": 100,
                "gap": 6,
                "padding": [16, 16],
                "children": [
                    {
                        "type": "text",
                        "content": f"항목 {i}",
                        "size": 15,
                        "font_style": "SemiBold",
                        "color": "#1A1A1A",
                    },
                    {
                        "type": "text",
                        "content": "설명 텍스트를 입력하세요.",
                        "size": 13,
                        "color": "#9E9E9E",
                    },
                ],
            }
        )
    return {
        "width": width,
        "height": height,
        "background": "#F5F5F5",
        "layout": "vertical",
        "align": "start",
        "cross_align": "center",
        "padding": [0, 20],
        "gap": 12,
        "children": children,
    }


def build_profile_page(
    name: str = "홍길동",
    bio: str = "한 줄 소개",
    width: int = 375,
    height: int = 812,
) -> dict[str, Any]:
    return {
        "width": width,
        "height": height,
        "background": "#FFFFFF",
        "layout": "vertical",
        "align": "center",
        "cross_align": "center",
        "padding": [40, 20],
        "gap": 16,
        "children": [
            {
                "type": "rect",
                "name": "Avatar",
                "width": 80,
                "height": 80,
                "fill": "#E0E0E0",
                "radius": 40,
            },
            {
                "type": "text",
                "content": name,
                "size": 20,
                "font_style": "Bold",
                "color": "#1A1A1A",
                "align": "CENTER",
            },
            {"type": "text", "content": bio, "size": 14, "color": "#6E6E6E", "align": "CENTER"},
            {"type": "divider", "width": 335, "height": 1},
            {"type": "button", "label": "프로필 편집", "fill": "#F0F0F0", "text_color": "#1A1A1A"},
        ],
    }
