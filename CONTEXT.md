# CONTEXT.md — 프로젝트 인수인계 문서

> 이 파일은 다른 계정 또는 새로운 Claude 세션에서 프로젝트를 이어받을 때 참고하는 문서입니다.
> 작업 흐름, 설계 결정, 현재 상태, 미완료 항목을 모두 담고 있습니다.

---

## 1. 프로젝트 목적

**Figma + Notion MCP Server**

Claude Code(또는 Claude Desktop, Cursor 등 MCP 클라이언트)에서:
- Figma 파일을 읽고 분석할 수 있도록
- Notion 문서를 읽고 편집할 수 있도록
- 자연어로 디자인을 설명하면 Figma에 자동으로 그려지도록

하는 Python MCP 서버입니다.

---

## 2. 작업 이력 (세션별 요약)

### 세션 1 — 초기 서버 구축
- FastMCP + FastAPI 기반으로 3개 MCP 엔드포인트 생성
  - `/figma` : Figma REST API 연동 (8개 도구)
  - `/notion` : Notion API 연동 (7개 도구)
  - `/project` : Figma + Notion 동시 읽기 (3개 도구)
- 초기 구조: 단일 파일 (`figma_server.py`, `notion_server.py`, `project_server.py`, `config.py`)

### 세션 2 — README 작성
- `README.md` 최초 작성 (설치, 사용법, 도구 목록, Claude Desktop 연결 방법)

### 세션 3 — 아키텍처 리팩토링 + CLAUDE.md 작성
- **3-레이어 구조**로 전면 리팩토링
  - `src/core/` : 인프라 (Settings, HTTP 클라이언트)
  - `src/services/` : 비즈니스 (API 호출, 응답 가공)
  - `src/mcp/` : 인터페이스 (MCP 도구 정의, 얇은 위임)
- 기존 평탄 파일 제거, `src/` 패키지 구조로 이전
- `pyproject.toml` 생성 (ruff + mypy 설정)
- `CLAUDE.md` 작성 (아키텍처, 컨벤션, 린트 가이드)

### 세션 4 — Figma Draw MCP 추가
- 자연어/JSON으로 디자인을 설명하면 Figma에 그려주는 기능 추가
- Figma REST API는 노드 생성 불가 → **Figma Plugin Script (JavaScript)** 를 생성하는 방식으로 구현
- 사용자가 생성된 JS를 Figma 콘솔에 붙여넣으면 자동으로 그려짐
- 신규 파일:
  - `src/services/figma_draw.py` : JS 코드 생성 서비스 (외부 API 호출 없음)
  - `src/mcp/draw.py` : `/draw` MCP 엔드포인트 (8개 도구)
- `main.py`에 `/draw` 마운트 추가

---

## 3. 현재 파일 구조 (전체)

```
PythonProject1/
├── main.py                        # FastAPI 앱 진입점 — 4개 MCP 마운트
├── pyproject.toml                 # ruff(린터/포매터) + mypy(타입) 설정
├── requirements.txt               # 의존 패키지
├── .env.example                   # 환경변수 템플릿
├── .env                           # 실제 토큰 (gitignore 대상)
├── CLAUDE.md                      # Claude Code용 프로젝트 가이드
├── CONTEXT.md                     # 이 파일 — 인수인계 문서
├── README.md                      # 사용자용 설명서
└── src/
    ├── __init__.py
    ├── core/
    │   ├── __init__.py
    │   ├── config.py              # Settings dataclass (frozen, lru_cache 싱글턴)
    │   └── http.py                # figma_client / notion_client async 컨텍스트 매니저
    ├── services/
    │   ├── __init__.py
    │   ├── figma.py               # FigmaService 클래스 (REST API 호출)
    │   ├── notion.py              # NotionService 클래스 (REST API 호출)
    │   └── figma_draw.py          # FigmaDrawService (JS Plugin Script 생성, API 없음)
    └── mcp/
        ├── __init__.py
        ├── figma.py               # figma_mcp — Figma 읽기 도구 8개
        ├── notion.py              # notion_mcp — Notion 읽기/쓰기 도구 7개
        ├── project.py             # project_mcp — 통합 도구 3개
        └── draw.py                # draw_mcp — 디자인 생성 도구 8개
```

---

## 4. MCP 엔드포인트 전체 목록

| 엔드포인트 | SSE URL | 도구 수 | 설명 |
|-----------|---------|---------|------|
| `/figma` | `http://localhost:8000/figma/sse` | 8 | Figma REST API 조회 |
| `/notion` | `http://localhost:8000/notion/sse` | 7 | Notion API 조회/편집 |
| `/project` | `http://localhost:8000/project/sse` | 3 | Figma + Notion 통합 |
| `/draw` | `http://localhost:8000/draw/sse` | 8 | 자연어 → Figma 디자인 생성 |

---

## 5. 도구 전체 목록

### `/figma` — Figma 읽기

| 도구 함수 | 파라미터 | 설명 |
|-----------|---------|------|
| `get_file` | `file_key` | 파일 구조(페이지 목록, 수정일) |
| `get_file_nodes` | `file_key`, `node_ids` | 특정 노드 세부 정보 |
| `get_file_components` | `file_key` | 컴포넌트 목록 |
| `get_file_styles` | `file_key` | 스타일(색상/텍스트/효과) 목록 |
| `get_image_urls` | `file_key`, `node_ids`, `scale`, `format` | 노드 렌더링 URL |
| `get_comments` | `file_key` | 댓글 목록 |
| `get_team_projects` | `team_id` | 팀 프로젝트 목록 |
| `get_project_files` | `project_id` | 프로젝트 내 파일 목록 |

### `/notion` — Notion 읽기/쓰기

| 도구 함수 | 파라미터 | 설명 |
|-----------|---------|------|
| `search_pages` | `query`, `filter_type` | 페이지/DB 검색 |
| `get_page` | `page_id` | 페이지 메타데이터 |
| `get_page_content` | `page_id` | 페이지 본문 블록 |
| `get_database` | `database_id` | DB 스키마 |
| `query_database` | `database_id`, `filter_json`, `sorts_json`, `page_size` | DB 쿼리 |
| `create_page` | `parent_page_id`, `title`, `content` | 페이지 생성 |
| `update_page_title` | `page_id`, `new_title` | 제목 수정 |

### `/project` — Figma + Notion 통합

| 도구 함수 | 파라미터 | 설명 |
|-----------|---------|------|
| `get_project_overview` | `figma_file_key`, `notion_page_id` | 두 소스 동시 요약 |
| `sync_figma_components_to_notion` | `figma_file_key`, `notion_database_id` | 컴포넌트 → Notion DB 동기화 |
| `get_design_doc_status` | `figma_file_key`, `notion_database_id`, `status_property` | 작업 상태 집계 |

### `/draw` — Figma 디자인 생성

| 도구 함수 | 파라미터 | 설명 |
|-----------|---------|------|
| `draw_design` | `spec_json`, `frame_name` | JSON 명세 → 자유 형식 디자인 |
| `draw_button` | `label`, `variant`, `width`, `height`, `radius` | 버튼 컴포넌트 |
| `draw_card` | `title`, `description`, `width`, `show_image` | 카드 컴포넌트 |
| `draw_navbar` | `title`, `show_back_button`, `width` | 내비게이션 바 |
| `draw_login_page` | `title`, `subtitle`, `button_label`, `show_social_login`, `width`, `height` | 로그인 페이지 |
| `draw_dashboard_page` | `title`, `card_count`, `width`, `height` | 대시보드 페이지 |
| `draw_profile_page` | `name`, `bio`, `width`, `height` | 프로필 페이지 |
| `draw_custom_page` | `page_name`, `sections_json`, `width`, `height`, `background` | 커스텀 페이지 |
| `get_draw_guide` | 없음 | 사용 가이드 반환 |

---

## 6. 핵심 설계 결정 및 이유

### 왜 3-레이어인가?
- `mcp/` 레이어가 API 호출을 직접 하면 테스트가 어렵고, 도구 정의와 로직이 뒤섞임
- `services/`를 독립시키면 FastMCP 없이도 서비스 로직을 단독 테스트 가능
- `core/`를 분리하면 HTTP 클라이언트(타임아웃, 헤더 등)를 한 곳에서 관리

### 왜 Figma Draw는 Plugin Script 방식인가?
- Figma REST API v1은 **읽기 전용**이 대부분. 노드(프레임, 텍스트 등) 생성 API가 없음
- Figma Variables REST API는 디자인 토큰만 가능 (색상, 수치 변수 등)
- Figma Plugin API는 JavaScript로 작성하며 Figma 앱 내부에서만 실행 가능
- 따라서: Python 서버가 Plugin Script JS를 생성 → 사용자가 Figma 콘솔에서 실행

### 왜 SSE transport인가?
- FastMCP가 지원하는 transport: `http`(streamable), `sse`, `stdio`
- Claude Desktop 공식 연결 방식이 SSE URL 기반
- `/figma/sse`, `/notion/sse` 등 직관적인 경로 구조

### 왜 Settings가 frozen dataclass인가?
- 불변성 보장 → 런타임 중 설정이 바뀌는 버그 방지
- `lru_cache` 싱글턴이므로 해시 가능해야 함 (`frozen=True` 필요)

---

## 7. 환경 설정

### 필수 환경변수 (`.env`)

```env
FIGMA_ACCESS_TOKEN=fig_xxxxxxxxxxxxxxxx   # Figma Personal Access Token
NOTION_API_KEY=secret_xxxxxxxxxxxxxxxx   # Notion Integration Secret
NOTION_VERSION=2022-06-28                # (선택) 기본값 있음
```

### 토큰 발급 위치
- **Figma**: [figma.com](https://figma.com) → 우측 상단 프로필 → Settings → Security → Personal access tokens
- **Notion**: [notion.so/my-integrations](https://www.notion.so/my-integrations) → New integration → Internal Integration Secret
  - ⚠️ 생성 후, 접근할 Notion 페이지/DB에서 우측 상단 `...` → Connections → 해당 Integration 추가 필수

### Python 버전
- **Python 3.11 이상** 필수 (`from __future__ import annotations`, match 등 사용)
- macOS에서는 `python3.11` 명령으로 실행

---

## 8. 실행 방법

```bash
# 1. 패키지 설치
pip install -r requirements.txt

# 2. 환경변수 설정
cp .env.example .env
# .env 파일 열어서 토큰 입력

# 3. 서버 실행
python3.11 main.py
# 또는
uvicorn main:app --reload --port 8000
```

서버 기동 후 `http://localhost:8000/` 에서 엔드포인트 목록 확인 가능.

---

## 9. Claude Desktop / Cursor 연결

`~/.claude/claude_desktop_config.json` (macOS):

```json
{
  "mcpServers": {
    "figma": { "url": "http://localhost:8000/figma/sse" },
    "notion": { "url": "http://localhost:8000/notion/sse" },
    "project": { "url": "http://localhost:8000/project/sse" },
    "draw": { "url": "http://localhost:8000/draw/sse" }
  }
}
```

저장 후 Claude Desktop 재시작.

---

## 10. `/draw` 엔드포인트 사용법 상세

### Figma 콘솔 실행 방법
1. Figma 데스크탑 앱 실행
2. 상단 메뉴 **Plugins → Development → Open Console**
3. MCP 도구가 반환한 `plugin_script` 값을 콘솔에 붙여넣기
4. Enter → 현재 페이지에 디자인이 그려짐

### `draw_design`에 사용되는 spec_json 형식

```json
{
  "width": 375,
  "height": 812,
  "background": "#FFFFFF",
  "layout": "vertical",
  "align": "center",
  "cross_align": "center",
  "padding": [24, 20],
  "gap": 16,
  "children": [
    { "type": "text", "content": "제목", "size": 24, "font_style": "Bold", "color": "#1A1A1A" },
    { "type": "button", "label": "확인", "fill": "#007AFF", "text_color": "#FFFFFF", "radius": 8 },
    { "type": "input", "placeholder": "이메일" },
    { "type": "card", "title": "카드", "children": [...] },
    { "type": "image", "width": 335, "height": 180, "label": "썸네일" },
    { "type": "divider" },
    { "type": "rect", "width": 80, "height": 80, "fill": "#E0E0E0", "radius": 40 },
    { "type": "frame", "layout": "horizontal", "children": [...] }
  ]
}
```

### 지원 child type 목록

| type | 필수 파라미터 | 설명 |
|------|-------------|------|
| `text` | `content` | 텍스트 노드 |
| `button` | `label` | 버튼 (fill, text_color, radius 옵션) |
| `input` | `placeholder` | 입력 필드 |
| `card` | - | 그림자 있는 카드 프레임 |
| `image` | `width`, `height` | 이미지 플레이스홀더 |
| `divider` | - | 구분선 (기본 1px) |
| `rect` | `width`, `height` | 사각형 도형 |
| `frame` | - | 중첩 가능한 프레임 |

---

## 11. 린트 & 타입 체크

```bash
ruff check .          # 린트 검사
ruff check . --fix    # 자동 수정
ruff format .         # 포매팅
mypy src/             # 타입 체크
```

설정 위치: `pyproject.toml`
- ruff: `target-version = "py311"`, `line-length = 100`
- mypy: `strict = true`

---

## 12. 미완료 / 향후 작업 아이디어

### 기능 확장
- [ ] `/draw` — `draw_form`, `draw_modal`, `draw_bottom_sheet` 등 컴포넌트 추가
- [ ] `/draw` — 생성된 Figma 프레임을 Notion 페이지에 자동 기록 (스크린샷 URL 포함)
- [ ] `/figma` — 파일 버전 히스토리 조회 (`get_versions`)
- [ ] `/figma` — Figma Variables(디자인 토큰) REST API 연동
- [ ] `/notion` — 블록 추가/수정/삭제 (`append_blocks`, `update_block`, `delete_block`)
- [ ] `/notion` — 데이터베이스에 행 생성 (`create_database_row`)

### 인프라
- [ ] 테스트 코드 작성 (`pytest` + `pytest-asyncio`)
  - `get_settings.cache_clear()` 패턴으로 Settings 모킹
  - `httpx.MockTransport`로 외부 API 모킹
- [ ] Docker 컨테이너화 (`Dockerfile`, `docker-compose.yml`)
- [ ] GitHub Actions CI (ruff + mypy + pytest)
- [ ] `.gitignore` 생성 (`.env`, `__pycache__`, `.mypy_cache` 등)

### draw 고도화
- [ ] 다크모드 지원 (`theme: "dark"` 파라미터)
- [ ] 한국어 폰트 지원 (Noto Sans KR 등 로드)
- [ ] Auto Layout gap/padding 세밀한 제어
- [ ] 실제 색상 팔레트 시스템 (시맨틱 토큰 — `primary`, `surface`, `error` 등)

---

## 13. 의존 패키지

```
fastmcp>=2.0.0      # MCP 서버 프레임워크
fastapi>=0.115.0    # HTTP 서버
uvicorn>=0.30.0     # ASGI 서버
httpx>=0.27.0       # 비동기 HTTP 클라이언트
python-dotenv>=1.0.0 # .env 로드
```

설치: `pip install -r requirements.txt`

---

## 14. 주의사항 / 트러블슈팅

### `FIGMA_ACCESS_TOKEN` 없이 import 시 KeyError
- `src/core/config.py`의 `Settings`가 초기화 시점에 `os.environ["FIGMA_ACCESS_TOKEN"]`을 읽음
- 테스트/디버그 시 `FIGMA_ACCESS_TOKEN=dummy NOTION_API_KEY=dummy python3.11 main.py` 형태로 실행

### FastMCP 버전 호환
- `fastmcp>=2.0.0` 필요. 1.x는 `http_app()` API가 다름
- `http_app(transport="sse")` 호출 시 내부 라우트: `/sse` (GET), `/messages/` (POST)

### Notion Integration 연결
- API 키를 만들었어도 Notion 페이지/DB에 Integration을 연결하지 않으면 403 에러
- 각 페이지 우측 상단 `...` → Connections → Integration 선택

### macOS Python 경로
- Homebrew Python: `/opt/homebrew/bin/python3.11`
- 시스템 python3와 다를 수 있으므로 `python3.11`로 명시 실행 권장
