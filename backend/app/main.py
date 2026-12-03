from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.app.db.database import ensure_schema_migrations
from backend.app.api.endpoints import router as api_router

# Ensure database tables and Phase 2 schema columns exist
ensure_schema_migrations()

app = FastAPI(
    title="Nebula9.ai - Property Risk Data Intelligence Platform (Phase 2)",
    description="Commercial property exposure ingestion, entity resolution, deterministic validation, 4-factor quality scoring & provenance API.",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API endpoints
app.include_router(api_router, prefix="/api")

@app.get("/api/health")
def health():
    return {"status": "ok", "phase": "Phase 2 - Validation & Quality Scoring"}

# Mount React production static files if built
frontend_dist = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")
else:
    @app.get("/")
    def root():
        return {
            "platform": "Nebula9.ai Property Risk Data Intelligence Platform",
            "phase": "Phase 2 - Validation, Duplicate Detection & Quality Scoring",
            "status": "operational",
            "docs_url": "/docs"
        }
