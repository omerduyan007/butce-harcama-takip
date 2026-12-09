# Sistem Mimarisi ve Mimari Karar Kayıtları (ARCHITECTURE)

**Proje:** Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi  
**Referans Belge:** [SRS.md](SRS.md)  
**Karşılanan Gereksinimler:**
- **Fonksiyonel Gereksinimler:** `FR-01`, `FR-02`, `FR-03`, `FR-04`, `FR-05`, `FR-06`, `FR-07`, `FR-08`, `FR-09`, `FR-10`
- **Fonksiyonel Olmayan Gereksinimler:** `NFR-01`, `NFR-02`, `NFR-03`, `NFR-04`, `NFR-05`, `NFR-06`, `NFR-07`, `NFR-08`, `NFR-09`

---

## 1. Katmanlı Mimari Diyagramı

Aşağıdaki diyagram; sunum (`React UI`), yönlendirme (`FastAPI Router`), iş mantığı (`Service`), veri erişim (`Repository`) ve kalıcılık (`SQLite`) katmanları arasındaki akışı; yan bileşen olarak konumlanan `AI Provider` (`Gemini API` + kural tabanlı yedek) ve olay tabanlı `Observer` dinleyicileriyle birlikte göstermektedir.

```mermaid
flowchart TB
    subgraph Client["Sunum Katmanı (Frontend)"]
        UI["React UI (Vite)"]
    end

    subgraph API["API / Yönlendirme Katmanı (FastAPI)"]
        AuthDep["JWT Auth Dependency (NFR-01)"]
        Router["FastAPI Routers (Auth, Transaction, Category, Budget, AI, Report)"]
        Schemas["Pydantic Schemas (Doğrulama & Serileştirme)"]
    end

    subgraph Domain["İş Mantığı Katmanı (Service & Desenler)"]
        Service["Domain Services (AuthService, TransactionService, BudgetService, ReportService)"]
        AIService["AIService (ai_enabled, Zaman Aşımı & Yedek Orkestrasyonu)"]
        Factory["Factories (TransactionFactory, AIProviderFactory)"]
        Strategy["Analysis Strategies (ForecastStrategy, AnomalyStrategy)"]
        EventBus["DomainEventBus (Subject)"]
    end

    subgraph Observers["Olay Dinleyicileri (Observer Katmanı)"]
        BudgetObs["BudgetAlertObserver (FR-04: %80 / %100 Eşik)"]
        AnomalyObs["AnomalyDetectionObserver (FR-08: Anomali İşaretleme)"]
        AuditObs["StructuredLogObserver (NFR-09: Hata & Kota Logları)"]
    end

    subgraph AILayer["AI Sağlayıcı Katmanı (Strategy)"]
        LLMInterface["LLMProvider (Soyut Arayüz)"]
        GeminiAdapter["GeminiProvider (<= 10 sn Zaman Aşımı)"]
        RuleFallback["RuleBasedFallbackProvider (Kural Tabanlı Yedek)"]
    end

    subgraph External["Dış Sistem"]
        GeminiAPI["Gemini API (Harici LLM)"]
    end

    subgraph DataAccess["Veri Erişim Katmanı (Repository)"]
        Repo["Repositories (UserRepo, TransactionRepo, CategoryRepo, BudgetRepo, AIUsageLogRepo)"]
        ORM["SQLAlchemy ORM Session"]
    end

    subgraph Persistence["Kalıcılık & Loglama"]
        SQLite[("SQLite Veritabanı")]
        LogFiles[("Yapılandırılmış Log Dosyaları")]
    end

    UI -->|"HTTPS / REST + Bearer JWT"| Router
    Router --> AuthDep
    Router --> Schemas
    Router -->|"DI ile çağrı"| Service
    Router -->|"DI ile çağrı"| AIService

    Service --> Factory
    Service --> Strategy
    Service -->|"Olay Yayınla (TransactionCreated)"| EventBus
    Service -->|"CRUD & Özet Sorgular"| Repo

    AIService -->|"Ana & Yedek Sağlayıcı Al"| Factory
    AIService -->|"1. Ana Sağlayıcıyı Dene / 2. Hata veya Zaman Aşımında Yedek"| LLMInterface
    AIService -->|"Özet & Kullanım Logu"| Repo

    EventBus -.->|"Bildir (bloklamaz, alerts yazar)"| BudgetObs
    EventBus -.->|"Bildir (bloklamaz, alerts yazar)"| AnomalyObs
    EventBus -.->|"Bildir"| AuditObs

    BudgetObs --> Repo
    AnomalyObs --> Repo
    AuditObs --> LogFiles

    LLMInterface -.-> GeminiAdapter
    LLMInterface -.-> RuleFallback
    GeminiAdapter -->|"Structured JSON (Anonim Özet)"| GeminiAPI

    Repo --> ORM
    ORM --> SQLite
```

---

## 2. Katmanların Sorumlulukları

- **Sunum Katmanı (`React UI`):** Kullanıcı etkileşimini, form doğrulamalarını, grafikli raporları (`FR-10`), bütçe/anomali uyarı rozetlerini (`FR-04`, `FR-08`) ve doğal dil ayrıştırma önizleme/onay ekranını (`FR-05`, `NFR-06`) yönetir. API anahtarı veya doğrudan veritabanı bilgisi barındırmaz; tüm iletişimi Bearer JWT üzerinden REST API ile yapar.
- **API / Yönlendirme Katmanı (`FastAPI Router` & `Pydantic Schemas`):** HTTP isteklerini karşılar, `JWT Auth Dependency` ile kimlik ve kullanıcı sahipliği (ownership) doğrulamasını (`NFR-01`) uygular ve Pydantic şemalarıyla girdi/çıktı sözleşmelerini denetler. İş mantığı veya SQL sorgusu içermez; yalnızca ilgili `Service` birimine delege eder (`NFR-03`).
- **İş Mantığı Katmanı (`Service`, `Factory`, `Strategy`):** Gelir/gider oluşturma, kategori silme, ay sonu tahmini (`FR-07`), anomali hesaplama (`FR-08`) ve KVKK `ai_enabled` kontrolü (`NFR-08`) gibi tüm alan kurallarını yürütür. Nesne üretimini `Factory` sınıflarına, değiştirilebilir algoritmaları `Strategy` arayüzlerine delege eder.
- **Olay Dinleyici Katmanı (`DomainEventBus` & `Observer`):** Yeni bir işlem kaydedildiğinde veya güncellendiğinde çekirdek CRUD akışını şişirmeden bütçe eşik kontrolünü (`FR-04`), anomali işaretlemesini (`FR-08`) ve yapılandırılmış olay kaydını (`NFR-09`) gevşek bağlı olarak tetikler.
- **AI Sağlayıcı Katmanı (`LLMProvider`, `GeminiProvider`, `RuleBasedFallbackProvider`):** `Gemini API` ile iletişimi tek bir soyut arayüz arkasında izole eder ve yanıtları `<= 10 sn` zaman aşımıyla sınırlar (`NFR-05`). Zaman aşımı veya erişim kesintisinde yedeğe düşme kararı `AIService` tarafından verilir; `AIService`, `AIProviderFactory`'nin sağladığı `RuleBasedFallbackProvider` yedek sağlayıcısına geçerek sistemin çalışmasını sürdürür (`NFR-07`).
- **Veri Erişim Katmanı (`Repository` & `SQLAlchemy ORM`):** Veritabanı okuma/yazma ve raporlama sorgularını (`FR-10`) soyut `Repository` arayüzleri üzerinden gerçekleştirir. İş mantığını SQL detaylarından ayırarak birim testlerde sahte (`fake`/`in-memory`) depolarla izolasyon sağlar (`NFR-02`, `NFR-04`).
- **Kalıcılık ve Loglama Katmanı (`SQLite` & Yapılandırılmış Log Dosyaları):** Kullanıcı, kategori, işlem, bütçe ve AI kullanım kayıtlarını ilişkisel bütünlük kurallarıyla (`PRAGMA foreign_keys = ON`) saklar. Uygulama hataları, zaman aşımları ve Gemini API kota metrikleri sistem yöneticisi için yapılandırılmış log dosyalarına yazılır (`NFR-09`).

---

## 3. Önerilen Klasör Yapısı

```text
butce-harcama-takip/
├── docs/
│   ├── SRS.md
│   ├── ARCHITECTURE.md
│   └── diagrams/
│       ├── 01-usecase.md
│       └── 02-er.md
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   ├── logging.py
│   │   │   └── database.py
│   │   ├── api/
│   │   │   ├── dependencies.py
│   │   │   └── routers/
│   │   │       ├── auth_router.py
│   │   │       ├── transaction_router.py
│   │   │       ├── category_router.py
│   │   │       ├── budget_router.py
│   │   │       ├── report_router.py
│   │   │       └── ai_router.py
│   │   ├── schemas/
│   │   │   ├── auth_schema.py
│   │   │   ├── transaction_schema.py
│   │   │   ├── category_schema.py
│   │   │   ├── budget_schema.py
│   │   │   ├── report_schema.py
│   │   │   └── ai_schema.py
│   │   ├── models/
│   │   │   ├── user_model.py
│   │   │   ├── category_model.py
│   │   │   ├── transaction_model.py
│   │   │   ├── budget_model.py
│   │   │   └── ai_usage_log_model.py
│   │   ├── repositories/
│   │   │   ├── base_repository.py
│   │   │   ├── user_repository.py
│   │   │   ├── category_repository.py
│   │   │   ├── transaction_repository.py
│   │   │   ├── budget_repository.py
│   │   │   └── ai_usage_log_repository.py
│   │   ├── services/
│   │   │   ├── auth_service.py
│   │   │   ├── transaction_service.py
│   │   │   ├── category_service.py
│   │   │   ├── budget_service.py
│   │   │   ├── report_service.py
│   │   │   └── ai_service.py
│   │   ├── factories/
│   │   │   ├── transaction_factory.py
│   │   │   └── ai_provider_factory.py
│   │   ├── strategies/
│   │   │   ├── llm_provider.py
│   │   │   ├── gemini_provider.py
│   │   │   ├── rule_based_fallback_provider.py
│   │   │   ├── forecast_strategy.py
│   │   │   └── anomaly_strategy.py
│   │   └── observers/
│   │       ├── event_bus.py
│   │       ├── budget_alert_observer.py
│   │       ├── anomaly_detection_observer.py
│   │       └── structured_log_observer.py
│   └── tests/
│       ├── unit/
│       │   ├── test_transaction_service.py
│       │   ├── test_budget_observer.py
│       │   ├── test_ai_fallback.py
│       │   └── test_forecast_and_anomaly.py
│       └── integration/
│           ├── test_auth_api.py
│           ├── test_transaction_api.py
│           └── test_report_api.py
├── frontend/
│   └── src/
│       ├── pages/
│       ├── components/
│       ├── services/
│       ├── hooks/
│       └── context/
└── requirements.txt
```

---

## 4. Mimari Karar Kayıtları (ADR)

| ADR ID | Karar | Alternatifler | Neden Bu Seçildi | İlgili FR / NFR | İlgili SOLID İlkesi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **ADR-01** | **Katmanlı Mimari (`Router → Service → Repository`) ve Dependency Injection (DI)** | 1) Tüm mantığın FastAPI route fonksiyonlarına yazılması (Transaction Script)<br>2) Tam mikroservis mimarisi | Route'ların SQL ve iş kurallarıyla şişmesini önler, tek sunucu / SQLite kısıtına uygundur ve FastAPI'nin yerleşik `Depends` mekanizmasıyla birim testlerde bağımlılık enjeksiyonunu kolaylaştırır. | `FR-01`..`FR-10`, `NFR-03`, `NFR-04` | **SRP, DIP** |
| **ADR-02** | **Repository Deseni ile Veri Erişim Soyutlaması** (`BaseRepository`, `TransactionRepository` vb.) | 1) Servis katmanında doğrudan SQLAlchemy `Session` sorguları yazmak<br>2) Active Record yaklaşımı | İş mantığını veritabanı teknolojisinden koparır; `pytest` testlerinde bellek içi/sahte depolarla hızlı ve izole test sağlar; ileride SQLite'tan PostgreSQL'e geçiş maliyetini düşürür (Risk `R-05`). | `FR-01`, `FR-02`, `FR-03`, `FR-10`, `NFR-02`, `NFR-03`, `NFR-04` | **SRP, DIP** |
| **ADR-03** | **Strategy Deseni ile AI Sağlayıcı ve Analiz Algoritmaları** (`LLMProvider`, `ForecastStrategy`, `AnomalyStrategy`) | 1) Gemini SDK'sını doğrudan servis sınıflarının içinde çağırmak<br>2) Tek bir sınıf içinde `if/else` dallanmasıyla algoritma seçmek | `GeminiProvider` yerine başka bir LLM sağlayıcısı veya yeni bir tahmin/anomali algoritması eklendiğinde mevcut servis kodu değişmez; testlerde `FakeLLMProvider` enjekte edilebilir. Uyumsuz SDK çağrıları gerektiğinde `GeminiProvider` içinde hafif Adapter sarmalayıcısı kullanılır. | `FR-05`, `FR-06`, `FR-07`, `FR-08`, `FR-09`, `NFR-02`, `NFR-04` | **OCP, DIP** |
| **ADR-04** | **Observer Deseni ile İşlem Sonrası Yan Etkiler** (`DomainEventBus`, `BudgetAlertObserver`, `AnomalyDetectionObserver`) | 1) `TransactionService.create()` içinde bütçe ve anomali servislerini doğrudan sıralı çağırmak<br>2) Harici mesaj kuyruğu (RabbitMQ / Celery) kurmak | Yeni gider eklendiğinde `%80 / %100` bütçe uyarısı ve anomali tespiti temel CRUD akışına sıkı bağlanmadan tetiklenir; ders kapsamındaki tek sunucu ortamında harici broker karmaşıklığı yaratmadan genişletilebilirlik sunar. Observer'lar çekirdek akışı bloklamaz ve sonuçlarını olay nesnesinin `alerts` listesine yazar. | `FR-04`, `FR-08`, `NFR-03`, `NFR-09` | **SRP, OCP** |
| **ADR-05** | **Factory Deseni ile Nesne Üretimi** (`TransactionFactory`, `AIProviderFactory`) | 1) İşlem ve sağlayıcı nesnelerini router/servis içinde doğrudan `new`/kurucu ile üretmek<br>2) Global singleton nesneler kullanmak | Manuel (`FR-02`) ve doğal dil (`FR-05`) kaynaklı gelir/gider nesnelerinin ortak doğrulama kurallarını (pozitif tutar, `Europe/Istanbul` varsayılan tarih) ve konfigürasyona göre `GeminiProvider` / `RuleBasedFallbackProvider` seçimini tek noktada toplar. | `FR-02`, `FR-05`, `FR-09`, `NFR-02`, `NFR-03` | **SRP, OCP** |
| **ADR-06** | **Zaman Aşımı (`<= 10 sn`) + Kural Tabanlı Yedek (`Timeout + Fallback`) ve KVKK Onay Kontrolü** | 1) Sınırsız bekleme süreli senkron AI çağrısı<br>2) AI hatasında tüm isteği `500` ile reddetmek<br>3) Yedeğe düşme mantığını doğrudan `GeminiProvider` içine gömmek | Yedeğe düşme kararını `AIService` verir: önce ana sağlayıcıyı (`GeminiProvider`, `<= 10 sn`) dener, zaman aşımı veya hata durumunda `AIProviderFactory`'nin sağladığı yedek sağlayıcıyı (`RuleBasedFallbackProvider`) kullanır. Böylece Gemini API kotası dolduğunda veya yanıt geciktiğinde temel CRUD kesintiye uğramaz (`R-01`). `user.ai_enabled = false` olduğunda AI çağrısı hiç yapılmaz ve yalnızca anonim özet metrikler gönderilir (`R-04`). | `FR-05`, `FR-06`, `FR-09`, `NFR-05`, `NFR-06`, `NFR-07`, `NFR-08`, `NFR-09` | **DIP** |
| **ADR-07** | **JWT (`60 dk`) + Tek Yönlü Parola Hash (`bcrypt`/`argon2`) ve Sahiplik (`Ownership`) Doğrulaması** | 1) Sunucu tarafı bellek içi oturum (stateful session cookie)<br>2) Parolaları simetrik şifreleme ile saklamak | React SPA ile durumsuz (stateless) ve standart Bearer token iletişimi sağlar; kısa ömürlü (`60 dk`) belirteç sızıntı riskini azaltır; her sorguda `user_id` filtresi zorunlu tutularak kullanıcılar arası veri izolasyonu garanti altına alınır. | `FR-01`, `FR-02`, `NFR-01` | **SRP** |
