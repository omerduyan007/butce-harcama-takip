"""SQLAlchemy veritabanı bağlantısı, PRAGMA foreign_keys ve başlangıç kategori tohumlama."""

import os
import sqlite3
from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

_BACKEND_DIR = Path(__file__).resolve().parents[2]
DATABASE_URL = os.getenv("DATABASE_URL")

if DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace(
        "postgresql://", "postgresql+psycopg://", 1
    )
elif os.getenv("RENDER"):
    raise RuntimeError("DATABASE_URL tanımlanmalı")
else:
    DATABASE_URL = f"sqlite:///{_BACKEND_DIR / 'butce.db'}"



class Base(DeclarativeBase):
    """Tüm ORM modellerinin türediği temel sınıf."""


@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, connection_record) -> None:
    """Her SQLite bağlantısında yabancı anahtar kısıtlarını etkinleştirir."""
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

DEFAULT_SYSTEM_CATEGORIES: tuple[tuple[str, str], ...] = (
    ("Market", "EXPENSE"),
    ("Fatura", "EXPENSE"),
    ("Ulaşım", "EXPENSE"),
    ("Eğlence", "EXPENSE"),
    ("Sağlık", "EXPENSE"),
    ("Diğer", "EXPENSE"),
    ("Maaş", "INCOME"),
)


def seed_default_categories(db: Session) -> None:
    """Varsayılan sistem kategorilerini idempotent biçimde ekler."""
    from app.models.category_model import Category

    existing = {
        (cat.name, cat.type)
        for cat in db.query(Category)
        .filter(Category.user_id.is_(None), Category.is_system.is_(True))
        .all()
    }

    added = False
    for name, cat_type in DEFAULT_SYSTEM_CATEGORIES:
        if (name, cat_type) not in existing:
            db.add(
                Category(
                    user_id=None,
                    name=name,
                    type=cat_type,
                    is_system=True,
                )
            )
            added = True

    if added:
        db.commit()


def init_db() -> None:
    """Tabloları oluşturur ve varsayılan sistem kategorilerini yükler."""
    # Modellerin Base.metadata'ya kaydolması için içe aktar
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_default_categories(db)


def get_db() -> Generator[Session, None, None]:
    """İstek başına SQLAlchemy oturumu sağlayan FastAPI bağımlılığı."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
