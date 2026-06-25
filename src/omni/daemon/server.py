"""Unified daemon — builds the FastAPI app.

Mounts:
  REST:  /v1/chat, /v1/chat/stream, /feedback, /health, /jobs/*
  WS:    /ws  (chat + job/robot events)
  JSON-RPC: POST /rpc  (initialize / conversation / job.* / etc.)
  Static: /  → frontend/dist (if built) or proxy to vite dev (5173)

Lifespan starts the HealthMonitor and (optionally) the Celery worker + beat
in-process.
"""
from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from omni.config import CONFIG_DIR, get_settings
from omni.daemon.jsonrpc import router as jsonrpc_router
from omni.daemon.rest import router as rest_router
from omni.daemon.ws_handler import router as ws_router
from omni.daemon.lifecycle import DaemonState
from omni.agent.routes import router as agent_router

log = logging.getLogger("omni.daemon")


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()
    state = DaemonState()
    app.state.omni = state
    # Start health monitor
    await state.start_health_monitor()
    # Optionally start scheduler (in-process Celery worker + beat)
    if s.flags.with_scheduler:
        try:
            state.start_scheduler_in_process()
        except Exception as e:
            log.warning("scheduler start failed: %s", e)
    try:
        yield
    finally:
        await state.stop_health_monitor()
        if state.scheduler_proc:
            state.scheduler_proc.terminate()


def build_app(with_scheduler: bool = False) -> FastAPI:
    s = get_settings()
    if with_scheduler:
        s.flags.with_scheduler = True
    app = FastAPI(
        title="OMNI-ASSISTANT",
        version="0.1.0",
        lifespan=lifespan,
    )
    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[s.daemon.frontend_origin, "*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    # Routers
    app.include_router(rest_router)
    app.include_router(ws_router)
    app.include_router(jsonrpc_router)
    app.include_router(agent_router)
    # Wire the agent runtime's broadcaster into the daemon's WS hub so
    # exec chunks / fs changes / approval requests reach the renderer.
    from omni.daemon.ws_handler import set_broadcaster as _ws_set_broadcaster
    from omni.agent.approvals import set_broadcaster as _ap_set_broadcaster
    from omni.agent.watcher import set_broadcaster as _w_set_broadcaster
    _ap_set_broadcaster(_ws_set_broadcaster())
    _w_set_broadcaster(_ws_set_broadcaster())
    # Static (frontend)
    if s.daemon.static_dir and s.daemon.static_dir.exists():
        app.mount("/", StaticFiles(directory=str(s.daemon.static_dir), html=True), name="static")
    else:
        @app.get("/")
        def root():
            return JSONResponse({
                "service": "omni-assistant",
                "version": "0.1.0",
                "note": "frontend not built; run `cd frontend && npm run dev` separately",
                "endpoints": ["/v1/chat", "/v1/chat/stream", "/ws", "/rpc", "/health", "/jobs"],
            })
    return app
