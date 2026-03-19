# CLAUDE.md — Figma + Notion MCP Server

Claude Code가 이 프로젝트를 다룰 때 반드시 참고하는 가이드입니다.

---

## 개요

Figma REST API와 Notion API를 **MCP(Model Context Protocol)** 도구로 노출하는 Python 서버입니다.
Claude Desktop, Cursor 등 MCP 클라이언트에서 Figma 파일과 Notion 문서를 직접 조회·편집할 수 있습니다.

- **런타임**: Python 3.11+
- **프레임워크**: FastMCP 2.x + FastAPI
- **전송 방식**: SSE (Server-Sent Events)
- **비동기 HTTP**: httpx AsyncClient

---

## 아키텍처

3-레이어 구조입니다. 레이어 간 의존 방향은 **단방향** (mcp → services → core) 입니다.

```
main.py                 ← 앱 조립 및 마운트 (진입점)
│
src/
├── core/               [인프라 레이어]
│   ├── config.py       ← 환경변수 → Settings 싱글턴 (lru_cache)
│   └── http.py         ← figma_client / notion_client 컨텍스트 매니저
│
├── services/           [비즈니스 레이어]
│   ├── figma.py        ← FigmaService: Figma REST API 호출 + 응답 가공
│   ├── notion.py       ← NotionService: Notion API 호출 + 응답 가공
│   └── figma_draw.py   ← FigmaDrawService: 디자인 명세 → Plugin Script 생성
│
└── mcp/                [인터페이스 레이어]
    ├── figma.py        ← figma_mcp (FastMCP 인스턴스) + @tool 정의
    ├── notion.py       ← notion_mcp + @tool 정의
    ├── project.py      ← project_mcp + @tool 정의 (두 서비스 동시 호출)
    └── draw.py         ← draw_mcp + @tool 정의 (디자인 생성)
```

### 레이어별 책임

| 레이어 | 책임 | 금지 사항 |
|--------|------|-----------|
| `core` | 설정 로드, HTTP 클라이언트 생성 | 비즈니스 로직, API 직접 호출 |
| `services` | API 호출, 응답 정규화, 오류 전파 | MCP 의존성, FastAPI 의존성 |
| `mcp` | MCP 도구 파라미터 정의, 서비스 위임 | 직접 API 호출, 응답 재가공 |

### figma_draw 서비스 특이사항

`figma_draw.py`는 외부 API를 호출하지 않으므로 `core/http.py`를 사용하지 않습니다.
순수 Python 함수로 **JavaScript 코드(Figma Plugin Script)** 를 문자열로 생성합니다.
Figma REST API로는 디자인 노드를 직접 생성할 수 없기 때문에 이 방식을 사용합니다.

---

## 설정

모든 설정은 `.env` → `src/core/config.py`의 `Settings` dataclass로 관리됩니다.

```env
FIGMA_ACCESS_TOKEN=fig_xxxxxxxx
NOTION_API_KEY=secret_xxxxxxxx
```

`get_settings()`는 `lru_cache`로 싱글턴을 반환합니다. 테스트 시 캐시를 초기화하려면:

```python
from src.core.config import get_settings
get_settings.cache_clear()
```

---

## 린트 & 포매팅

**ruff**를 린터와 포매터로 모두 사용합니다. `pyproject.toml`에 설정이 있습니다.

```bash
# 린트 검사
ruff check .

# 린트 자동 수정
ruff check . --fix

# 포매팅
ruff format .

# 타입 체크
mypy src/
```

코드 변경 후에는 항상 위 명령을 순서대로 실행하세요.

---

## 코딩 컨벤션

### Python

- **`from __future__ import annotations`** 를 모든 파일 첫 줄에 작성합니다.
- 타입 힌트는 **필수**입니다. `dict` 대신 `dict[str, Any]`, `list` 대신 `list[str]` 형식으로 씁니다.
- 함수·메서드는 모두 **async**로 작성합니다 (서비스, MCP 도구).
- 외부 API 호출은 반드시 `src/core/http.py`의 컨텍스트 매니저를 통해 수행합니다. `httpx.AsyncClient()`를 직접 생성하지 않습니다.
- `import json` 등 표준 라이브러리는 **파일 최상단**에 import합니다 (함수 내부 지연 import 금지).

### 네이밍

| 대상 | 규칙 | 예시 |
|------|------|------|
| 파일·모듈 | `snake_case` | `figma_service.py` |
| 클래스 | `PascalCase` | `FigmaService` |
| 함수·변수 | `snake_case` | `get_file_components` |
| 상수 | `UPPER_SNAKE_CASE` | `FIGMA_BASE_URL` |
| 비공개 헬퍼 | 언더스코어 prefix | `_summarize_page` |
| MCP 인스턴스 | `{domain}_mcp` | `figma_mcp` |
| 서비스 인스턴스 (mcp 레이어) | `_svc` 또는 `_{domain}` | `_svc`, `_figma` |

### MCP 도구 작성 규칙

- 도구 함수는 **서비스 메서드에 1:1 위임**합니다. 로직을 직접 작성하지 않습니다.
- 도구 docstring은 **한국어**로 작성하며, `Args:` 섹션을 반드시 포함합니다.
- 반환 타입은 `dict`로 선언합니다 (MCP가 JSON 직렬화를 담당).

### 서비스 작성 규칙

- 클래스 `__init__`은 `Settings` 의 하위 설정 객체만 받습니다 (`FigmaSettings`, `NotionSettings`).
- API 응답 원본 전체를 반환하지 않습니다. 필요한 필드만 추려 정규화된 dict를 반환합니다.
- 병렬 호출이 필요할 경우 `asyncio.gather()`를 사용합니다.

### 커밋 메시지

```
<type>: <요약> (한국어 가능)

feat:   새 기능 추가
fix:    버그 수정
refactor: 기능 변경 없는 코드 개선
chore:  설정, 의존성 변경
docs:   문서 변경
```

---

## 새 도구 추가 방법

1. `src/services/{figma|notion}.py`에 서비스 메서드 추가
2. `src/mcp/{figma|notion|project}.py`에 `@{domain}_mcp.tool()` 데코레이터로 도구 등록
3. 기존 패턴(얇은 위임)을 따릅니다

```python
# services/figma.py
async def get_versions(self, file_key: str) -> dict[str, Any]:
    async with figma_client(self._settings.access_token) as client:
        resp = await client.get(f"{self._settings.base_url}/files/{file_key}/versions")
        resp.raise_for_status()
        return resp.json()

# mcp/figma.py
@figma_mcp.tool()
async def get_versions(file_key: str) -> dict:
    """파일의 버전 히스토리를 가져옵니다.

    Args:
        file_key: Figma 파일 키
    """
    return await _svc.get_versions(file_key)
```

---

## 금지 사항

- `src/mcp/` 레이어에서 `httpx`를 직접 import하지 않습니다 (`project.py`의 예외 처리 목적 제외).
- `src/services/`에서 `fastmcp`를 import하지 않습니다.
- `get_settings()`를 함수 내부에서 반복 호출하지 않습니다. 모듈 수준 `_svc` 변수로 한 번만 생성합니다.
- 환경변수를 `os.getenv()`로 직접 읽지 않습니다. 반드시 `get_settings()`를 사용합니다.
