import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from database import engine
import models  # ensure all models are registered

_backend_dir = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(_backend_dir, "..", "frontend", "out")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup if they don't exist yet.
    models.Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Trust & Safety Campaign Review API",
    description="AI-assisted campaign review system — FixtureProvider by default, OpenAI optional.",
    version="1.0.0",
    lifespan=lifespan,
)

# ── Routers ────────────────────────────────────────────────────────────────────
from routers import campaigns, reviews, audit, eval, debug  # noqa: E402

app.include_router(campaigns.router, prefix="/api/campaigns", tags=["campaigns"])
app.include_router(reviews.router, prefix="/api/reviews", tags=["reviews"])
app.include_router(audit.router, prefix="/api/audit", tags=["audit"])
app.include_router(eval.router, prefix="/api/eval", tags=["evaluation"])
app.include_router(debug.router, prefix="/api/debug", tags=["debug"])


# ── Health ─────────────────────────────────────────────────────────────────────
@app.get("/api/health", tags=["system"])
def health():
    return {"status": "ok", "version": "1.0.0"}


# ── Static frontend (Next.js export) ──────────────────────────────────────────
# Served only when the built output exists; API still works without it.
if os.path.isdir(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
else:
    @app.get("/", tags=["system"])
    def root():
        return {
            "message": "API is running. Frontend not built yet — see README.",
            "docs": "/docs",
        }
