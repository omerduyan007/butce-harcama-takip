"""Pytest ortak yapılandırması ve bellek içi SQLite oturum fikstürleri."""

import os
from collections.abc import Generator

# Test ortamında JWT_SECRET tanımlı değilse varsayılan test anahtarı ata
os.environ.setdefault("JWT_SECRET", "test-secret-key-for-pytest-only-32bytes")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.core.database import Base, get_db, seed_default_categories
from app.main import app


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Her test için izole, bellek içi SQLite veritabanı ve oturumu sağlar."""
    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=test_engine)
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=test_engine
    )

    session = TestingSessionLocal()
    seed_default_categories(session)
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Bellek içi test veritabanını kullanan FastAPI TestClient örneği döner."""

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
