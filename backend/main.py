"""
TAS — Autonomous AI Intelligence & On-chain Verification Network
FastAPI application entry point.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import get_settings
from backend.database import init_db
from backend.api import investigations, analytics, blockchain_routes

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Decentralized AI investigation protocol with contradiction intelligence, "
        "evidence fingerprinting, and Gno.land on-chain verification."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(investigations.router, prefix="/api", tags=["investigations"])
app.include_router(analytics.router, prefix="/api", tags=["analytics"])
app.include_router(blockchain_routes.router, prefix="/api/blockchain", tags=["blockchain"])


@app.get("/health")
def health():
    return {
        "status": "ok",
        "version": settings.app_version,
        "database": "sqlite" if "sqlite" in settings.database_url else "postgres",
        "gno_network": settings.gno_chain_id,
    }


@app.get("/")
def root():
    return {
        "name": settings.app_name,
        "tagline": "Investigate. Corroborate. Challenge. Verify. Preserve.",
        "docs": "/docs",
        "health": "/health",
    }
