"""MCP module: mounts the MCP servers inside the same app, at /mcp/<name>/mcp.

The stubs are mocks, so they are mounted only when the profile is not production.
"""
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from mcp.server.transport_security import TransportSecuritySettings

from app.core.settings import Settings
from app.modules.mcp.registry import SERVERS, build_server

router = APIRouter()


def setup(app: FastAPI, settings: Settings) -> None:
    if settings.app_profile == "production":
        return
    for name in SERVERS:
        server = build_server(name)
        # Host checking is off: these mocks run only in dev and test, where the host name varies.
        security = TransportSecuritySettings(enable_dns_rebinding_protection=False)
        app.mount(f"/mcp/{name}", server.streamable_http_app(stateless_http=True, json_response=True,
                                                             transport_security=security))
        app.state.module_lifespans.append(_run_sessions(server))


def _run_sessions(server):
    @asynccontextmanager
    async def factory():
        async with server.session_manager.run():
            yield

    return factory
