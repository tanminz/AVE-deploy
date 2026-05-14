from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os
import pathlib
from dotenv import load_dotenv

from api.routes import router
from api.auth import router as auth_router
from config.settings import settings
from db.database import init_db

load_dotenv()

app = FastAPI(
    title="AI Audit Tool MVP",
    description="End-to-end audit automation: upload to output",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(router)


@app.on_event("startup")
async def startup() -> None:
    init_db()


@app.get("/health")
def health():
    return {"status": "ok", "llm_provider": settings.llm_provider}


# Serve React SPA — must be registered last so API routes take priority
_dist = pathlib.Path(__file__).parent / "frontend" / "dist"
if _dist.exists():
    _assets = _dist / "assets"
    if _assets.exists():
        app.mount("/assets", StaticFiles(directory=str(_assets)), name="assets")

    @app.api_route("/{full_path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    async def spa_fallback(full_path: str):
        candidate = _dist / full_path
        if candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(_dist / "index.html"))
