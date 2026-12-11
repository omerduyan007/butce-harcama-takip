"""Kimlik doğrulama uç noktaları ve veritabanı kısıtları için pytest testleri."""

from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.category_model import Category
from app.models.transaction_model import Transaction
from app.models.user_model import User
from app.repositories.category_repository import SqlAlchemyCategoryRepository


def test_register_success(client: TestClient) -> None:
    """Geçerli bilgilerle kayıt 201 döner ve parola özeti yanıtta yer almaz."""
    response = client.post(
        "/api/auth/register",
        json={
            "email": "test@example.com",
            "password": "GucluParola123",
            "full_name": "Test Kullanıcı",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@example.com"
    assert data["full_name"] == "Test Kullanıcı"
    assert "password_hash" not in data


def test_register_duplicate_email_returns_409(client: TestClient) -> None:
    """Aynı e-posta ile ikinci kayıt denemesi 409 Conflict döner."""
    payload = {
        "email": "ayni@example.com",
        "password": "GucluParola123",
        "full_name": "İlk Kullanıcı",
    }
    first = client.post("/api/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post("/api/auth/register", json=payload)
    assert second.status_code == 409


def test_login_success_and_wrong_password_returns_401(client: TestClient) -> None:
    """Doğru bilgilerle giriş 200 ve token döner; yanlış parola 401 döner."""
    client.post(
        "/api/auth/register",
        json={
            "email": "giris@example.com",
            "password": "GucluParola123",
            "full_name": "Giriş Kullanıcısı",
        },
    )

    ok_resp = client.post(
        "/api/auth/login",
        json={"email": "giris@example.com", "password": "GucluParola123"},
    )
    assert ok_resp.status_code == 200
    token_data = ok_resp.json()
    assert token_data["token_type"] == "bearer"
    assert token_data["access_token"]

    bad_resp = client.post(
        "/api/auth/login",
        json={"email": "giris@example.com", "password": "YanlisParola"},
    )
    assert bad_resp.status_code == 401


def test_me_without_token_returns_401_and_with_token_returns_200(
    client: TestClient,
) -> None:
    """/api/auth/me tokensiz 401, geçerli Bearer token ile 200 döner."""
    unauth = client.get("/api/auth/me")
    assert unauth.status_code == 401

    client.post(
        "/api/auth/register",
        json={
            "email": "me@example.com",
            "password": "GucluParola123",
            "full_name": "Profil Kullanıcısı",
        },
    )
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "me@example.com", "password": "GucluParola123"},
    )
    token = login_resp.json()["access_token"]

    me_resp = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "me@example.com"


def test_category_delete_sets_transaction_category_id_to_null(
    db_session: Session,
) -> None:
    """FR-03: Özel kategori silinince işlem silinmez, category_id NULL olur."""
    user = User(
        email="kategori@example.com",
        password_hash="hashed",
        full_name="Kategori Test",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    cat_repo = SqlAlchemyCategoryRepository(db_session)
    custom_cat = cat_repo.save(
        Category(
            user_id=user.id,
            name="Kahve",
            type="EXPENSE",
            is_system=False,
        )
    )

    tx = Transaction(
        user_id=user.id,
        category_id=custom_cat.id,
        type="EXPENSE",
        amount_kurus=15000,
        transaction_date=date(2026, 12, 10),
        description="Latte",
    )
    db_session.add(tx)
    db_session.commit()
    tx_id = tx.id

    deleted = cat_repo.delete_custom(user_id=user.id, category_id=custom_cat.id)
    assert deleted is True

    db_session.expire_all()
    persisted_tx = db_session.get(Transaction, tx_id)
    assert persisted_tx is not None
    assert persisted_tx.category_id is None


@pytest.mark.parametrize("invalid_amount", [0, -500])
def test_transaction_non_positive_amount_rejected_by_check_constraint(
    db_session: Session, invalid_amount: int
) -> None:
    """FR-02: Sıfır veya negatif tutarlı işlem CHECK kısıtı ile reddedilir."""
    user = User(
        email=f"tutar{invalid_amount}@example.com",
        password_hash="hashed",
        full_name="Tutar Test",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    tx = Transaction(
        user_id=user.id,
        category_id=None,
        type="EXPENSE",
        amount_kurus=invalid_amount,
        transaction_date=date(2026, 12, 10),
        description="Geçersiz tutar",
    )
    db_session.add(tx)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
