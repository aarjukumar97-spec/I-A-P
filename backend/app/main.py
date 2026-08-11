from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import router
from app.config import Settings
from app.database import Repository
from app.services import ImageService


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or Settings()
    repo = Repository(app_settings.database_path)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        app_settings.uploads_dir.mkdir(parents=True, exist_ok=True)
        repo.initialize()
        yield

    app = FastAPI(
        title=app_settings.app_name,
        version="1.0.0",
        description="Create bounding-box and polygon annotations and export JSON or COCO datasets.",
        lifespan=lifespan,
    )
    app.state.settings = app_settings
    app.state.repository = repo
    app.state.image_service = ImageService(repo, app_settings)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    mount_frontend(app, app_settings.frontend_dir)
    return app


def mount_frontend(app: FastAPI, configured_dir: Path | None) -> None:
    frontend_dir = configured_dir or Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if not frontend_dir.exists():
        return
    assets_dir = frontend_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str) -> FileResponse:
        candidate = frontend_dir / path
        if path and candidate.is_file() and frontend_dir in candidate.resolve().parents:
            return FileResponse(candidate)
        return FileResponse(frontend_dir / "index.html")


app = create_app()
