"""Kategori ve işlem CRUD uç noktaları entegrasyon testleri (bellek içi SQLite)."""

from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient


def _register_and_login(
    client: TestClient, email: str, full_name: str = "Test Kullanıcı"
) -> str:
    """Kullanıcı kaydı oluşturur ve Bearer JWT belirteci döner."""
    reg_resp = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "GucluParola123!",
            "full_name": full_name,
        },
    )
    assert reg_resp.status_code == 201

    login_resp = client.post(
        "/api/auth/login",
        json={"email": email, "password": "GucluParola123!"},
    )
    assert login_resp.status_code == 200
    return login_resp.json()["access_token"]


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_transaction_crud_lifecycle(client: TestClient) -> None:
    """İşlem ekleme, listeleme, güncelleme ve silme akışı uçtan uca çalışır."""
    token = _register_and_login(client, "crud@example.com")
    headers = _auth_headers(token)

    categories = client.get("/api/categories", headers=headers).json()
    market_cat = next(c for c in categories if c["name"] == "Market")

    # Ekle
    create_resp = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "category_id": market_cat["id"],
            "type": "EXPENSE",
            "amount": "250.50",
            "transaction_date": "2026-12-10",
            "description": "Haftalık market",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["amount"] == "250.50"
    assert created["category_id"] == market_cat["id"]
    tx_id = created["id"]

    # Listele
    list_resp = client.get("/api/transactions", headers=headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    # Güncelle
    update_resp = client.put(
        f"/api/transactions/{tx_id}",
        headers=headers,
        json={"amount": "300.75", "description": "Güncel market"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["amount"] == "300.75"
    assert update_resp.json()["description"] == "Güncel market"

    # Sil
    del_resp = client.delete(f"/api/transactions/{tx_id}", headers=headers)
    assert del_resp.status_code == 204

    # Silindikten sonra 404
    get_resp = client.get(f"/api/transactions/{tx_id}", headers=headers)
    assert get_resp.status_code == 404


def test_transaction_amount_validation_returns_422(client: TestClient) -> None:
    """Tutar <= 0 veya 3 ondalık basamaklı (12.345) olduğunda 422 döner."""
    token = _register_and_login(client, "amount@example.com")
    headers = _auth_headers(token)

    for bad_amount in ["0", "-10.50", "12.345"]:
        resp = client.post(
            "/api/transactions",
            headers=headers,
            json={
                "type": "EXPENSE",
                "amount": bad_amount,
                "description": "Geçersiz tutar",
            },
        )
        assert resp.status_code == 422


def test_transaction_without_date_defaults_to_today(client: TestClient) -> None:
    """Tarih verilmeden eklenen işlem kullanıcının saat dilimindeki bugüne yazılır."""
    token = _register_and_login(client, "today@example.com")
    headers = _auth_headers(token)

    expected_today = datetime.now(ZoneInfo("Europe/Istanbul")).date().isoformat()
    resp = client.post(
        "/api/transactions",
        headers=headers,
        json={"type": "INCOME", "amount": "1500.00", "description": "Ek gelir"},
    )
    assert resp.status_code == 201
    assert resp.json()["transaction_date"] == expected_today


def test_expense_with_income_category_returns_422(client: TestClient) -> None:
    """Gider işlemine gelir kategorisi atanmak istendiğinde 422 döner."""
    token = _register_and_login(client, "mismatch@example.com")
    headers = _auth_headers(token)

    categories = client.get("/api/categories", headers=headers).json()
    salary_cat = next(c for c in categories if c["name"] == "Maaş" and c["type"] == "INCOME")

    resp = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "category_id": salary_cat["id"],
            "type": "EXPENSE",
            "amount": "100.00",
            "description": "Tür uyumsuzluğu",
        },
    )
    assert resp.status_code == 422


def test_user_isolation_returns_404(client: TestClient) -> None:
    """Kullanıcı A, kullanıcı B'nin işlemini ve özel kategorisini göremez/değiştiremez (404)."""
    token_a = _register_and_login(client, "usera@example.com", "Kullanıcı A")
    token_b = _register_and_login(client, "userb@example.com", "Kullanıcı B")
    headers_a = _auth_headers(token_a)
    headers_b = _auth_headers(token_b)

    # Kullanıcı B özel kategori ve işlem oluşturur
    cat_b = client.post(
        "/api/categories",
        headers=headers_b,
        json={"name": "B Özel", "type": "EXPENSE"},
    )
    assert cat_b.status_code == 201
    cat_b_id = cat_b.json()["id"]

    tx_b = client.post(
        "/api/transactions",
        headers=headers_b,
        json={"category_id": cat_b_id, "type": "EXPENSE", "amount": "99.90"},
    )
    assert tx_b.status_code == 201
    tx_b_id = tx_b.json()["id"]

    # Kullanıcı A erişemez
    assert client.get(f"/api/transactions/{tx_b_id}", headers=headers_a).status_code == 404
    assert (
        client.put(
            f"/api/transactions/{tx_b_id}",
            headers=headers_a,
            json={"amount": "50.00"},
        ).status_code
        == 404
    )
    assert client.delete(f"/api/transactions/{tx_b_id}", headers=headers_a).status_code == 404

    assert (
        client.put(
            f"/api/categories/{cat_b_id}",
            headers=headers_a,
            json={"name": "Ele Geçir"},
        ).status_code
        == 404
    )
    assert client.delete(f"/api/categories/{cat_b_id}", headers=headers_a).status_code == 404
    assert (
        client.post(
            "/api/transactions",
            headers=headers_a,
            json={"category_id": cat_b_id, "type": "EXPENSE", "amount": "10.00"},
        ).status_code
        == 404
    )


def test_system_category_cannot_be_modified_or_deleted(client: TestClient) -> None:
    """Sistem kategorileri güncellenemez veya silinemez (403)."""
    token = _register_and_login(client, "syscat@example.com")
    headers = _auth_headers(token)

    categories = client.get("/api/categories", headers=headers).json()
    system_cat = next(c for c in categories if c["is_system"] is True)

    put_resp = client.put(
        f"/api/categories/{system_cat['id']}",
        headers=headers,
        json={"name": "Değiştir"},
    )
    assert put_resp.status_code == 403

    del_resp = client.delete(f"/api/categories/{system_cat['id']}", headers=headers)
    assert del_resp.status_code == 403


def test_deleting_custom_category_sets_transaction_category_to_null(
    client: TestClient,
) -> None:
    """Özel kategori silindiğinde bağlı işlemler korunur ve category_id NULL olur (FR-03)."""
    token = _register_and_login(client, "setnull@example.com")
    headers = _auth_headers(token)

    cat_resp = client.post(
        "/api/categories",
        headers=headers,
        json={"name": "Kahve", "type": "EXPENSE"},
    )
    assert cat_resp.status_code == 201
    cat_id = cat_resp.json()["id"]

    tx_resp = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "category_id": cat_id,
            "type": "EXPENSE",
            "amount": "85.00",
            "description": "Latte",
        },
    )
    assert tx_resp.status_code == 201
    tx_id = tx_resp.json()["id"]

    del_resp = client.delete(f"/api/categories/{cat_id}", headers=headers)
    assert del_resp.status_code == 204

    get_tx = client.get(f"/api/transactions/{tx_id}", headers=headers)
    assert get_tx.status_code == 200
    assert get_tx.json()["category_id"] is None


def test_transaction_date_and_type_filters(client: TestClient) -> None:
    """Tarih aralığı ve işlem türü filtreleri doğru sonuçları döner."""
    token = _register_and_login(client, "filter@example.com")
    headers = _auth_headers(token)

    client.post(
        "/api/transactions",
        headers=headers,
        json={"type": "EXPENSE", "amount": "50.00", "transaction_date": "2026-11-15"},
    )
    client.post(
        "/api/transactions",
        headers=headers,
        json={"type": "EXPENSE", "amount": "120.00", "transaction_date": "2026-12-05"},
    )
    client.post(
        "/api/transactions",
        headers=headers,
        json={"type": "INCOME", "amount": "5000.00", "transaction_date": "2026-12-10"},
    )

    dec_resp = client.get(
        "/api/transactions",
        headers=headers,
        params={"start_date": "2026-12-01", "end_date": "2026-12-31"},
    )
    assert dec_resp.status_code == 200
    assert len(dec_resp.json()) == 2

    dec_expense_resp = client.get(
        "/api/transactions",
        headers=headers,
        params={
            "start_date": "2026-12-01",
            "end_date": "2026-12-31",
            "type": "EXPENSE",
        },
    )
    assert dec_expense_resp.status_code == 200
    data = dec_expense_resp.json()
    assert len(data) == 1
    assert data[0]["amount"] == "120.00"
