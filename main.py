from fastapi import FastAPI

from src.core.config import get_settings
from src.mcp.draw import draw_mcp
from src.mcp.figma import figma_mcp
from src.mcp.notion import notion_mcp
from src.mcp.project import project_mcp

app = FastAPI(
    title="Figma + Notion + Asana MCP Server",
    description="Figma, Notion, Asana를 연결하는 MCP 서버",
    version="1.1.0",
)

app.mount("/figma", figma_mcp.http_app(transport="sse"))
app.mount("/notion", notion_mcp.http_app(transport="sse"))
app.mount("/project", project_mcp.http_app(transport="sse"))
app.mount("/draw", draw_mcp.http_app(transport="sse"))

if get_settings().asana.enabled:
    from src.mcp.asana import asana_mcp

    app.mount("/asana", asana_mcp.http_app(transport="sse"))


@app.get("/")
async def root() -> dict:
    endpoints = {
        "figma": "http://localhost:8000/figma/sse",
        "notion": "http://localhost:8000/notion/sse",
        "project": "http://localhost:8000/project/sse",
        "draw": "http://localhost:8000/draw/sse",
    }
    if get_settings().asana.enabled:
        endpoints["asana"] = "http://localhost:8000/asana/sse"
    return {"service": "Figma + Notion + Asana MCP Server", "mcp_endpoints": endpoints}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
