"""Serves the built frontend from the backend: one server, no containers (decision D-021).

Files in the folder are served as they are. Any other path that is not the API or an MCP server gets
index.html, so the app's own routes (for example /lead/board) work after a page reload.
"""
from pathlib import Path

from starlette.exceptions import HTTPException
from starlette.staticfiles import StaticFiles

API_PREFIXES = ("api/", "mcp/", "docs", "openapi.json", "health")


class SinglePageApp(StaticFiles):
    def __init__(self, directory: Path):
        super().__init__(directory=directory, html=True)

    async def get_response(self, path: str, scope):
        try:
            return await super().get_response(path, scope)
        except HTTPException as exc:
            # on Windows Starlette hands the path over with backslashes
            if exc.status_code == 404 and not path.replace("\\", "/").startswith(API_PREFIXES):
                return await super().get_response("index.html", scope)
            raise
