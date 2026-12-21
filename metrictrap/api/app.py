"""FastAPI application factory for local-only MetricTrap backend."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from ..config import ROOT_DIR, default_db_path
from ..workers.executor import Supervisor
from .dependencies import set_supervisor
from .routes import (
    agents,
    analytics,
    environments,
    experiments,
    policies,
    predictions,
    reports,
    simulation,
    training,
)

FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    manager = Supervisor(default_db_path())
    manager.start()
    set_supervisor(manager)
    try:
        yield
    finally:
        manager.close()
        set_supervisor(None)


def create_app() -> FastAPI:
    app = FastAPI(title="MetricTrap", version="1.1", lifespan=lifespan)
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
    )
    # Register literal sub-routes (/findings, /export/{fmt}) before /{artifact}
    app.include_router(analytics.router)
    app.include_router(reports.router)
    app.include_router(experiments.router)
    app.include_router(environments.router)
    app.include_router(agents.router)
    app.include_router(training.router)
    app.include_router(simulation.router)
    app.include_router(policies.router)
    app.include_router(predictions.router)

    @app.get("/api/health", include_in_schema=False)
    def health():
        return {"status": "ok", "version": "1.1"}

    if FRONTEND_DIST.exists():
        assets_dir = FRONTEND_DIST / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

        @app.get("/", include_in_schema=False)
        def homepage():
            return FileResponse(FRONTEND_DIST / "index.html")

        @app.get("/{file_name:path}", include_in_schema=False)
        def static_or_spa(file_name: str):
            target = (FRONTEND_DIST / file_name).resolve()
            if str(target).startswith(str(FRONTEND_DIST.resolve())) and target.is_file():
                return FileResponse(target)
            return FileResponse(FRONTEND_DIST / "index.html")
    else:

        @app.get("/", include_in_schema=False)
        def homepage_fallback():
            return JSONResponse(
                {
                    "service": "MetricTrap API",
                    "docs": "/docs",
                    "note": "Build the frontend with: npm --prefix frontend run build",
                }
            )

    return app


app = create_app()
