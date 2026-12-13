# Test Raporu (Test Report)

Bu belge, `backend/tests/` altındaki otomatik `pytest` test takımının yapısını, her test dosyasının doğruladığı gereksinimleri ve dosya bazlı test fonksiyonu sayımını sunar.

---

## 1. Test Klasör Yapısı

Tüm testler, [conftest.py](../backend/tests/conftest.py) üzerinden her test için izole bir **bellek içi SQLite (`sqlite:///:memory:`)** veritabanı ve `FastAPI TestClient` kullanarak çalışır. Gerçek Gemini API'ye hiçbir testte ağ çağrısı yapılmaz; AI testleri sahte (`fake`) sağlayıcı enjeksiyonu kullanır (`NFR-04`).

```text
backend/tests/
├── conftest.py
├── test_auth_and_models.py
├── unit/
│   ├── test_transaction_factory.py
│   ├── test_budget_observer.py
│   ├── test_ai_fallback.py
│   └── test_forecast_and_anomaly.py
└── integration/
    ├── test_category_and_transaction_api.py
    ├── test_budget_api.py
    ├── test_ai_api.py
    └── test_report_api.py
```

---

## 2. Dosya Bazlı Test Envanteri ve Doğrulama Kapsamı

Dosyalardaki test fonksiyonları ve parametreli senaryolar tek tek sayılarak doğrulanmıştır:

| Dosya | Tür | Test Sayısı | Doğrulanan Senaryolar ve Gereksinimler |
| :--- | :--- | :---: | :--- |
| [test_auth_and_models.py](../backend/tests/test_auth_and_models.py) | Entegrasyon & Model | 7 *(6 fonksiyon; 1'i 2 parametreli)* | `FR-01` kayıt (`201`, parola özeti gizli), mükerrer e-posta (`409`), giriş + yanlış parola (`401`), `/api/auth/me` tokensiz (`401`) ve tokenli (`200`); `FR-03` kategori silinince `category_id = NULL`; `FR-02` `amount_kurus <= 0` (`0`, `-500`) veritabanı `CHECK` kısıtı. |
| [unit/test_transaction_factory.py](../backend/tests/unit/test_transaction_factory.py) | Birim | 4 | `TransactionFactory`: `Decimal` TL → kuruş dönüşümü (`float` yok), `<= 0` ve 3 ondalık basamaklı (`12.345`) tutarların reddi, tarihsiz işlemde `user.timezone` bugünün atanması, geçersiz işlem türü (`TRANSFER`) ve sıfır kuruşun reddi. |
| [unit/test_budget_observer.py](../backend/tests/unit/test_budget_observer.py) | Birim | 2 | `DomainEventBus`: sahte gözlemcinin (`_FakeRecordingObserver`) senkron bildirim alıp `alerts` doldurması; hata fırlatan gözlemcinin (`_FailingObserver`) işlem kaydını bozmaması ve sonraki gözlemcinin çalışmaya devam etmesi. |
| [unit/test_ai_fallback.py](../backend/tests/unit/test_ai_fallback.py) | Birim | 6 | `RuleBasedProvider`: `"dün markette 250 TL harcadım"`, TL sembolü/binlik ayracı (`1.250,50 TL`, `180₺`), `"evvelsi gün"`, kategori anahtar kelimeleri (`Market` genişletilmiş kelimeleri `manav`, `bakkal`, `kasap`, `fırın`, `pazar` dahil), tutarsız metinde `amount_kurus=None`; `mask_pii` e-posta/telefon maskeleme; `AIProviderFactory` anahtar yokken `RuleBasedProvider` üretimi. |
| [unit/test_forecast_and_anomaly.py](../backend/tests/unit/test_forecast_and_anomaly.py) | Birim | 5 | `MovingAverageForecastStrategy` (0, 1, 2, 3+ ay); `ZScoreAnomalyStrategy` (<5 kayıt `False`, sabit veri `False`, uç değer `True`); `ReportService`'e sahte strateji takılabilmesi (Strategy değiştirilebilirliği); `AnomalyObserver` `alerts` yazımı + `is_anomaly` işaretleme ve hata izolasyonu. |
| [integration/test_category_and_transaction_api.py](../backend/tests/integration/test_category_and_transaction_api.py) | Entegrasyon | 8 | İşlem CRUD döngüsü (ekle/listele/güncelle/sil), tutar `<= 0` ve `12.345` için `422`, tarihsiz işlemde bugünün atanması, gider+gelir kategorisi uyumsuzluğunda `422`, kullanıcı A/B izolasyonu (`404`), sistem kategorisinin düzenlenememesi/silinememesi (`403`), özel kategori silinince işlemin `category_id=NULL` kalması, tarih aralığı ve tür filtreleri. |
| [integration/test_budget_api.py](../backend/tests/integration/test_budget_api.py) | Entegrasyon | 5 | Bütçe eşikleri (`< %80` boş, `%80` `WARNING`, `%100` `EXCEEDED`) ve `/api/budgets/status`; gelir işleminin uyarı üretmemesi; farklı ayın harcamasının sayılmaması; başka kullanıcının harcamasının sayılmaması ve bütçe izolasyonu (`404`); bütçe CRUD ve işlem güncellemesinde uyarı tetiklenmesi. |
| [integration/test_ai_api.py](../backend/tests/integration/test_ai_api.py) | Entegrasyon | 5 | Gemini zaman aşımında `RuleBasedProvider` yedeğine geçiş (`parsed_by="rule_based"`), `transactions` tablosuna yazılmaması ve `AI_USAGE_LOG`'a `TIMEOUT` + `FALLBACK` düşmesi; `PATCH /api/auth/me` ile `ai_enabled=false` yapıldığında `403` ve Gemini çağrılmaması; tutarsız metinde `422` (`"Tutar anlaşılamadı, lütfen düzeltin"`); PII maskeleme; kullanıcı kategori izolasyonu ve tokensiz `401`. |
| [integration/test_report_api.py](../backend/tests/integration/test_report_api.py) | Entegrasyon | 2 | Kategori dağılımı yüzdeleri toplamı (~100), `"Diğer / Kategorisiz"` dahil, gelir-gider ayrımı, farklı ay/kullanıcı izolasyonu ve `/api/reports/summary`; `/api/reports/forecast`, `AnomalyObserver` ile işaretlenen işlemin `/api/reports/anomalies` listesinde görünmesi ve tokensiz `401`. |

**Toplam Test Sayısı (Dosyalardan Doğrulanan):** 17 birim testi + 26 entegrasyon/model testi = 43 test fonksiyonu. Bir test parametreli (iki girdi: 0 ve -500) olduğu için pytest toplam 44 senaryo çalıştırır (44 passed).

---

## 3. Testlerin Çalıştırılması

Sanal ortam aktifken `backend/` klasöründen aşağıdaki komut çalıştırılır:

```bash
cd backend
python -m pytest -v
```

---

## 4. Test Çalıştırma Sonucu

> *Not: Aşağıdaki alan son çalıştırma çıktısının (ör. `44 passed`) kullanıcı tarafından eklenmesi için bırakılmıştır.*

```text
44 passed, 2 warnings in 15.41s
```
