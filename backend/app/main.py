"""FastAPI ana uygulama giriş noktası."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers.ai_router import router as ai_router
from app.api.routers.auth_router import router as auth_router
from app.api.routers.budget_router import router as budget_router
from app.api.routers.category_router import router as category_router
from app.api.routers.report_router import router as report_router
from app.api.routers.transaction_router import router as transaction_router
from app.core.database import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Uygulama açılışında veritabanı tablolarını ve varsayılan kategorileri hazırlar."""
    init_db()
    yield


app = FastAPI(
    title="Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth_router)
app.include_router(category_router)
app.include_router(transaction_router)
app.include_router(budget_router)
app.include_router(ai_router)
app.include_router(report_router)


@app.get("/health", tags=["Sistem"])
def health_check() -> dict[str, str]:
    """Uygulama sağlık kontrolü uç noktası."""
    return {"status": "ok"}
