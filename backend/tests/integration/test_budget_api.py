"""Bütçe CRUD, aylık durum ve BudgetAlertObserver entegrasyon testleri."""

from fastapi.testclient import TestClient


def _register_and_login(
    client: TestClient, email: str, full_name: str = "Test Kullanıcı"
) -> str:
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


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_budget_thresholds_below_warning_and_exceeded(client: TestClient) -> None:
    """Harcama %80 altındayken alerts boş, %80'de WARNING, %100'de EXCEEDED döner."""
    token = _register_and_login(client, "threshold@example.com")
    headers = _headers(token)

    categories = client.get("/api/categories", headers=headers).json()
    market_cat = next(c for c in categories if c["name"] == "Market")

    # Market kategorisi için 1000 TL aylık limit tanımla
    b_resp = client.post(
        "/api/budgets",
        headers=headers,
        json={
            "category_id": market_cat["id"],
            "month": "2026-12",
            "limit": "1000.00",
        },
    )
    assert b_resp.status_code == 201
    assert b_resp.json()["limit"] == "1000.00"

    # %50 -> alerts boş
    tx1 = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "category_id": market_cat["id"],
            "type": "EXPENSE",
            "amount": "500.00",
            "transaction_date": "2026-12-05",
        },
    )
    assert tx1.status_code == 201
    assert tx1.json()["alerts"] == []

    # Toplam 800 TL (%80) -> WARNING
    tx2 = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "category_id": market_cat["id"],
            "type": "EXPENSE",
            "amount": "300.00",
            "transaction_date": "2026-12-10",
        },
    )
    assert tx2.status_code == 201
    alerts_80 = tx2.json()["alerts"]
    assert len(alerts_80) == 1
    assert alerts_80[0]["level"] == "WARNING"
    assert alerts_80[0]["category_name"] == "Market"
    assert alerts_80[0]["limit_tl"] == "1000.00"
    assert alerts_80[0]["spent_tl"] == "800.00"
    assert alerts_80[0]["percentage"] == 80.0

    # Toplam 1050 TL (%105) -> EXCEEDED
    tx3 = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "category_id": market_cat["id"],
            "type": "EXPENSE",
            "amount": "250.00",
            "transaction_date": "2026-12-12",
        },
    )
    assert tx3.status_code == 201
    alerts_100 = tx3.json()["alerts"]
    assert len(alerts_100) == 1
    assert alerts_100[0]["level"] == "EXCEEDED"
    assert alerts_100[0]["spent_tl"] == "1050.00"

    # Aylık durum uç noktası kontrolü
    status_resp = client.get(
        "/api/budgets/status", headers=headers, params={"month": "2026-12"}
    )
    assert status_resp.status_code == 200
    status_items = status_resp.json()
    assert len(status_items) == 1
    assert status_items[0]["status"] == "EXCEEDED"
    assert status_items[0]["spent"] == "1050.00"
    assert status_items[0]["limit"] == "1000.00"


def test_income_transaction_does_not_trigger_budget_alert(client: TestClient) -> None:
    """Gelir (INCOME) işlemi bütçe uyarısı üretmez."""
    token = _register_and_login(client, "income_budget@example.com")
    headers = _headers(token)

    # Genel aylık bütçe: 500 TL
    client.post(
        "/api/budgets",
        headers=headers,
        json={"category_id": None, "month": "2026-12", "limit": "500.00"},
    )

    resp = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "INCOME",
            "amount": "5000.00",
            "transaction_date": "2026-12-10",
            "description": "Maaş",
        },
    )
    assert resp.status_code == 201
    assert resp.json()["alerts"] == []


def test_other_month_expenses_are_not_counted(client: TestClient) -> None:
    """Farklı aydaki harcamalar hedef ayın bütçe hesabına dahil edilmez."""
    token = _register_and_login(client, "months@example.com")
    headers = _headers(token)

    client.post(
        "/api/budgets",
        headers=headers,
        json={"category_id": None, "month": "2026-12", "limit": "1000.00"},
    )

    # Kasım ayında 900 TL harcama -> Aralık bütçesini etkilemez
    nov_tx = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "EXPENSE",
            "amount": "900.00",
            "transaction_date": "2026-11-20",
        },
    )
    assert nov_tx.status_code == 201
    assert nov_tx.json()["alerts"] == []

    # Aralık ayında 200 TL harcama -> %20, uyarı yok
    dec_tx = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "EXPENSE",
            "amount": "200.00",
            "transaction_date": "2026-12-05",
        },
    )
    assert dec_tx.status_code == 201
    assert dec_tx.json()["alerts"] == []


def test_other_user_expenses_and_budget_isolation(client: TestClient) -> None:
    """Başka kullanıcının harcaması sayılmaz ve başkasının bütçesi 404 döner."""
    token_a = _register_and_login(client, "budget_a@example.com", "Kullanıcı A")
    token_b = _register_and_login(client, "budget_b@example.com", "Kullanıcı B")
    headers_a = _headers(token_a)
    headers_b = _headers(token_b)

    # Kullanıcı A 1000 TL genel bütçe tanımlar
    budget_a = client.post(
        "/api/budgets",
        headers=headers_a,
        json={"category_id": None, "month": "2026-12", "limit": "1000.00"},
    )
    assert budget_a.status_code == 201
    budget_a_id = budget_a.json()["id"]

    # Kullanıcı B aynı ayda 5000 TL harcar
    client.post(
        "/api/transactions",
        headers=headers_b,
        json={
            "type": "EXPENSE",
            "amount": "5000.00",
            "transaction_date": "2026-12-05",
        },
    )

    # Kullanıcı A 100 TL harcar -> B'nin harcaması sayılmadığı için uyarı yok
    tx_a = client.post(
        "/api/transactions",
        headers=headers_a,
        json={
            "type": "EXPENSE",
            "amount": "100.00",
            "transaction_date": "2026-12-06",
        },
    )
    assert tx_a.status_code == 201
    assert tx_a.json()["alerts"] == []

    # Kullanıcı B, Kullanıcı A'nın bütçesini güncelleyemez veya silemez (404)
    assert (
        client.put(
            f"/api/budgets/{budget_a_id}",
            headers=headers_b,
            json={"limit": "2000.00"},
        ).status_code
        == 404
    )
    assert (
        client.delete(f"/api/budgets/{budget_a_id}", headers=headers_b).status_code
        == 404
    )


def test_budget_crud_and_transaction_update_triggers_alert(client: TestClient) -> None:
    """Bütçe güncelleme/silme ve işlem güncellemesinde bütçe uyarısı çalışır."""
    token = _register_and_login(client, "budget_crud@example.com")
    headers = _headers(token)

    b_resp = client.post(
        "/api/budgets",
        headers=headers,
        json={"category_id": None, "month": "2026-12", "limit": "500.00"},
    )
    assert b_resp.status_code == 201
    budget_id = b_resp.json()["id"]

    # PUT /api/budgets/{id}
    upd_b = client.put(
        f"/api/budgets/{budget_id}",
        headers=headers,
        json={"limit": "1000.00"},
    )
    assert upd_b.status_code == 200
    assert upd_b.json()["limit"] == "1000.00"

    # İşlem ekle (%50), sonra %90'a güncelle -> WARNING
    tx = client.post(
        "/api/transactions",
        headers=headers,
        json={"type": "EXPENSE", "amount": "500.00", "transaction_date": "2026-12-10"},
    ).json()
    assert tx["alerts"] == []

    upd_tx = client.put(
        f"/api/transactions/{tx['id']}",
        headers=headers,
        json={"amount": "900.00"},
    )
    assert upd_tx.status_code == 200
    assert len(upd_tx.json()["alerts"]) == 1
    assert upd_tx.json()["alerts"][0]["level"] == "WARNING"

    # DELETE /api/budgets/{id}
    del_b = client.delete(f"/api/budgets/{budget_id}", headers=headers)
    assert del_b.status_code == 204
    assert client.get("/api/budgets", headers=headers).json() == []
