"""Raporlama, harcama tahmini ve anomali uç noktaları entegrasyon testleri."""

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


def test_category_breakdown_summary_and_isolation(client: TestClient) -> None:
    """Kategori yüzdeleri ~100 toplar, gelir giderden ayrıdır ve ay/kullanıcı verisi karışmaz."""
    token_a = _register_and_login(client, "rep_a@example.com", "Kullanıcı A")
    token_b = _register_and_login(client, "rep_b@example.com", "Kullanıcı B")
    headers_a = _headers(token_a)
    headers_b = _headers(token_b)

    categories = client.get("/api/categories", headers=headers_a).json()
    market_id = next(c["id"] for c in categories if c["name"] == "Market")
    ulasim_id = next(c["id"] for c in categories if c["name"] == "Ulaşım")
    maas_id = next(c["id"] for c in categories if c["name"] == "Maaş")

    # Kullanıcı A - Aralık 2026: 1000 TL gelir, 400 TL gider (Market 250 + Ulaşım 50 + Kategorisiz 100)
    client.post(
        "/api/transactions",
        headers=headers_a,
        json={
            "category_id": maas_id,
            "type": "INCOME",
            "amount": "1000.00",
            "transaction_date": "2026-12-01",
        },
    )
    client.post(
        "/api/transactions",
        headers=headers_a,
        json={
            "category_id": market_id,
            "type": "EXPENSE",
            "amount": "250.00",
            "transaction_date": "2026-12-05",
        },
    )
    client.post(
        "/api/transactions",
        headers=headers_a,
        json={
            "category_id": ulasim_id,
            "type": "EXPENSE",
            "amount": "50.00",
            "transaction_date": "2026-12-06",
        },
    )
    client.post(
        "/api/transactions",
        headers=headers_a,
        json={
            "category_id": None,
            "type": "EXPENSE",
            "amount": "100.00",
            "transaction_date": "2026-12-07",
        },
    )
    # Farklı ay (Kasım 2026) - Aralık raporuna karışmamalı
    client.post(
        "/api/transactions",
        headers=headers_a,
        json={
            "category_id": market_id,
            "type": "EXPENSE",
            "amount": "900.00",
            "transaction_date": "2026-11-15",
        },
    )
    # Farklı kullanıcı (Kullanıcı B) - Kullanıcı A raporuna karışmamalı
    client.post(
        "/api/transactions",
        headers=headers_b,
        json={
            "category_id": market_id,
            "type": "EXPENSE",
            "amount": "5000.00",
            "transaction_date": "2026-12-10",
        },
    )

    breakdown = client.get(
        "/api/reports/category-breakdown",
        headers=headers_a,
        params={"month": "2026-12"},
    )
    assert breakdown.status_code == 200
    b_data = breakdown.json()
    assert b_data["total_expense_tl"] == "400.00"
    assert len(b_data["items"]) == 3
    pct_sum = sum(item["percentage"] for item in b_data["items"])
    assert 99.9 <= pct_sum <= 100.1
    assert any(item["category_name"] == "Diğer / Kategorisiz" for item in b_data["items"])

    summary = client.get(
        "/api/reports/summary",
        headers=headers_a,
        params={"month": "2026-12"},
    )
    assert summary.status_code == 200
    s_data = summary.json()
    assert s_data["total_income_tl"] == "1000.00"
    assert s_data["total_expense_tl"] == "400.00"
    assert s_data["net_tl"] == "600.00"


def test_forecast_and_anomaly_endpoints(client: TestClient) -> None:
    """Tahmin uç noktası ve AnomalyObserver ile işaretlenen anomali raporu çalışır."""
    token = _register_and_login(client, "forecast_anom@example.com")
    headers = _headers(token)

    categories = client.get("/api/categories", headers=headers).json()
    market_id = next(c["id"] for c in categories if c["name"] == "Market")

    # 3 farklı ayda harcama ekle: 100, 200, 300 -> ortalama 200 TL
    # Aynı zamanda Market kategorisinde 5 normal harcama + 1 uç değer oluştur
    normal_amounts = ["100.00", "110.00", "90.00", "105.00", "95.00"]
    dates = [
        "2026-10-05",
        "2026-10-10",
        "2026-11-05",
        "2026-11-10",
        "2026-12-01",
    ]
    for amt, dt in zip(normal_amounts, dates, strict=True):
        r = client.post(
            "/api/transactions",
            headers=headers,
            json={
                "category_id": market_id,
                "type": "EXPENSE",
                "amount": amt,
                "transaction_date": dt,
            },
        )
        assert r.status_code == 201
        assert not any(a.get("type") == "ANOMALY" for a in r.json()["alerts"])

    # 6. işlem belirgin uç değer (2000 TL) -> AnomalyObserver tetiklenir
    outlier_resp = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "category_id": market_id,
            "type": "EXPENSE",
            "amount": "2000.00",
            "transaction_date": "2026-12-12",
            "description": "Olağan dışı market",
        },
    )
    assert outlier_resp.status_code == 201
    alerts = outlier_resp.json()["alerts"]
    assert any(a.get("type") == "ANOMALY" for a in alerts)

    # Anomali raporu
    anom_resp = client.get(
        "/api/reports/anomalies",
        headers=headers,
        params={"month": "2026-12"},
    )
    assert anom_resp.status_code == 200
    anomalies = anom_resp.json()
    assert len(anomalies) == 1
    assert anomalies[0]["amount_tl"] == "2000.00"
    assert anomalies[0]["category_name"] == "Market"

    # Tahmin raporu: Ekim (210) + Kasım (195) + Aralık (2095) = 2500 / 3 = 833.33
    forecast_resp = client.get("/api/reports/forecast", headers=headers)
    assert forecast_resp.status_code == 200
    f_data = forecast_resp.json()
    assert f_data["months_used"] == 3
    assert f_data["predicted_amount_tl"] == "833.33"

    # JWT olmadan 401
    assert client.get("/api/reports/forecast").status_code == 401
