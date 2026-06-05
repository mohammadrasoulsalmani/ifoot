import logging
from contextlib import asynccontextmanager
from pathlib import Path

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.core.middleware import SecurityHeadersMiddleware
from app.core.database import init_db, async_session_factory
from app.core.redis import close_redis
from app.api.routes import api_router
from app.services.notifications import notify_upcoming_match_deadlines

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler()
STATIC_DIR = Path(__file__).resolve().parent / "static"


async def _run_notifications():
    try:
        async with async_session_factory() as session:
            sent = await notify_upcoming_match_deadlines(session)
            if sent:
                logger.info("Sent %d match deadline reminders", sent)
    except Exception as e:
        logger.warning("Notification job failed: %s", e)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    settings = get_settings()
    if settings.ENABLE_SCHEDULER:
        scheduler.add_job(_run_notifications, "interval", minutes=5, id="match_reminders")
        scheduler.start()
        logger.info("Scheduler started (match reminders every 5 min)")
    yield
    if scheduler.running:
        scheduler.shutdown()
    await close_redis()


app = FastAPI(
    title="Football Prediction Platform",
    description="Stage-based football prediction API for Telegram & Bale bots",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "football-predict", "version": "2.0.0"}


if STATIC_DIR.exists():
    user_static = STATIC_DIR / "user"
    if user_static.exists():
        app.mount("/u/assets", StaticFiles(directory=user_static), name="user-assets")

        @app.get("/u/live/{stage_id}")
        async def serve_live_page(stage_id: str):
            page = user_static / "live.html"
            if page.exists():
                return FileResponse(page)
            raise HTTPException(status_code=404)

        @app.get("/u/profile")
        async def serve_profile_page():
            page = user_static / "profile.html"
            if page.exists():
                return FileResponse(page)
            raise HTTPException(status_code=404)

        @app.get("/u/me")
        async def serve_me_page():
            page = user_static / "me.html"
            if page.exists():
                return FileResponse(page)
            raise HTTPException(status_code=404)

    app.mount("/admin/assets", StaticFiles(directory=STATIC_DIR / "admin"), name="admin-assets")

    @app.get("/admin")
    @app.get("/admin/{path:path}")
    async def serve_admin(path: str = ""):
        index = STATIC_DIR / "admin" / "index.html"
        if index.exists():
            return FileResponse(index)
        return {"error": "Admin dashboard not found. See dashboard/README.md"}
