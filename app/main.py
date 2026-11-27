# Requirement 0.3, 2.1, 3.1, 3.2, 3.3 - FastAPI application entrypoint, startup schema/view initialization, static UI mount, and router registration.
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db, init_db
from app.errors import register_exception_handlers
from app.routers.analytics import router as analytics_router
from app.routers.conferences import router as conferences_router
from app.routers.operations import router as operations_router
from app.routers.papers import router as papers_router
from app.routers.reviews import router as reviews_router
from app.routers.schedule import router as schedule_router
from app.routers.sessions import router as sessions_router
from app.routers.tracks import router as tracks_router
from app.routers.users import router as users_router

STATIC_DIR = Path(__file__).resolve().parent / "static"


# Requirement 2.1, 2.8 - Initialize database tables, constraints, and view on application startup.
@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    init_db()
    yield


app = FastAPI(
    title="Research Conference Management Service",
    version="0.1.0",
    lifespan=lifespan,
)

# Requirement 3.1, 3.2 - Register global error handlers, static assets, and domain/analytics/operations routers.
register_exception_handlers(app)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(conferences_router)
app.include_router(tracks_router)
app.include_router(analytics_router)
app.include_router(schedule_router)
app.include_router(operations_router)
app.include_router(users_router)
app.include_router(papers_router)
app.include_router(reviews_router)
app.include_router(sessions_router)


# Requirement 0.3, 0.4, 3.1, 3.3 - Minimal static HTML web interface (authentication excluded).
@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    return HTMLResponse(content=html, status_code=200)


# Requirement 0.3, 3.3 - Health check verifying live PostgreSQL connectivity.
@app.get("/health")
def health(db: Session = Depends(get_db)) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=503, detail=f"Database connectivity check failed: {exc}"
        ) from exc
    return {"status": "ok"}
