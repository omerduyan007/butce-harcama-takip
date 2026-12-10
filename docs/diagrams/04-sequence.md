# Sıra Diyagramları (Sequence Diagrams)

**Proje:** Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi  
**Referans Belgeler:** [SRS.md](../SRS.md), [ARCHITECTURE.md](../ARCHITECTURE.md), [01-usecase.md](01-usecase.md), [03-class.md](03-class.md)  
**Karşılanan Gereksinimler:**
- **Fonksiyonel Gereksinimler:** `FR-02`, `FR-03`, `FR-04`, `FR-05`, `FR-08`
- **Fonksiyonel Olmayan Gereksinimler:** `NFR-01`, `NFR-05`, `NFR-06`, `NFR-07`, `NFR-08`, `NFR-09`

---

## 1. Doğal Dille Harcama Ekleme (`UC-03`, `FR-05`)

Bu diyagram; `UserRepository` üzerinden `ai_enabled` kontrolünü (`NFR-08`), `GeminiProvider` zaman aşımına/hataya düştüğünde `AIService`'in istisnayı yakalayıp `RuleBasedProvider` yedeğine geçişini (`ADR-06`, `NFR-07`), her AI çağrısının `AIUsageLogRepository` ile kaydedilmesini (`NFR-09`) ve **yalnızca kullanıcı onayından sonra** `CategoryRepository` tür doğrulamasıyla `TransactionRepository`'ye yazılmasını gösterir.

```mermaid
sequenceDiagram
    autonumber
    actor User as Kullanıcı
    participant UI as React UI
    participant Router as FastAPI Router
    participant TxService as TransactionService
    participant AIService as AIService
    participant UserRepo as UserRepository
    participant Gemini as GeminiProvider
    participant Fallback as RuleBasedProvider
    participant LogRepo as AIUsageLogRepository
    participant CatRepo as CategoryRepository
    participant TxFactory as TransactionFactory
    participant TxRepo as TransactionRepository
    participant EventBus as DomainEventBus
    participant BudgetObs as BudgetAlertObserver
    participant AnomalyObs as AnomalyObserver

    Note over User,UI: Aşama 1: Doğal Dil Ayrıştırma ve Önizleme (Veritabanına işlem kaydı yok)
    User->>UI: "dün markette 250 TL harcadım" metnini girer
    UI->>Router: POST /api/ai/parse-transaction (Bearer JWT)
    Router->>Router: JWT ve sahiplik doğrulaması (NFR-01)
    Router->>TxService: parse_natural_language(user_id, text)
    TxService->>AIService: parse_expense(user_id, text)
    AIService->>UserRepo: get_by_id(user_id)
    UserRepo-->>AIService: User (ai_enabled, timezone="Europe/Istanbul")

    alt user.ai_enabled == false (NFR-08)
        AIService-->>TxService: AIDisabledError
        TxService-->>Router: 403 / AI özellikleri kapalı bilgisi
        Router-->>UI: Türkçe bilgilendirme mesajı
        UI-->>User: AI kapalı olduğunu bildirir ve manuel forma (UC-02) yönlendirir
        Note over Gemini,TxRepo: GeminiProvider çağrılmaz, TransactionRepository'ye yazılmaz
    else user.ai_enabled == true
        alt GeminiProvider <= 10 sn içinde geçerli yanıt döner
            AIService->>Gemini: parse_expense(text, tz="Europe/Istanbul")
            Gemini-->>AIService: Structured JSON (tutar, tarih, kategori, açıklama)
            AIService->>AIService: Pydantic şema doğrulaması
            AIService->>LogRepo: save(AIUsageLog(status="SUCCESS", provider="gemini", tokens, latency_ms))
        else GeminiProvider zaman aşımı (> 10 sn) veya API/Kota hatası (NFR-07)
            AIService->>Gemini: parse_expense(text, tz="Europe/Istanbul")
            Gemini--xAIService: TimeoutError / QuotaExceededError
            AIService->>LogRepo: save(AIUsageLog(status="TIMEOUT" veya "ERROR", provider="gemini", error_code))
            AIService->>Fallback: parse_expense(text, tz="Europe/Istanbul")
            Fallback-->>AIService: Kural tabanlı ayrıştırma sonucu
            AIService->>LogRepo: save(AIUsageLog(status="FALLBACK", provider="rule_based", latency_ms))
        end

        AIService-->>TxService: ExpensePreview (provider_used bilgisiyle)
        TxService-->>Router: ExpensePreview
        Router-->>UI: 200 OK (Önizleme verisi)
        UI-->>User: Ayrıştırılan tutar, tarih ve kategoriyi önizlemede gösterir

        Note over User,AnomalyObs: Aşama 2: Kullanıcı Onayı ve Kalıcı Kayıt (FR-05)
        alt Kullanıcı önizlemeyi onaylar (gerekirse düzenleyip)
            User->>UI: "Onayla ve Kaydet" butonuna tıklar
            UI->>Router: POST /api/transactions (Bearer JWT, onaylı payload)
            Router->>TxService: create_transaction(user_id, payload)
            TxService->>CatRepo: get_by_id(user_id, payload.category_id)
            CatRepo-->>TxService: Category (type kontrolü)
            TxService->>TxService: TRANSACTION.type ve CATEGORY.type uyumu doğrula
            TxService->>TxFactory: create_from_nlp(user_id, payload)
            TxFactory-->>TxService: Transaction (amount_kurus=25000, source="NLP")
            TxService->>TxRepo: save(transaction)
            TxRepo-->>TxService: Kaydedilen Transaction
            TxService->>EventBus: publish(TransactionCreatedEvent(tx, alerts=[]))
            EventBus->>BudgetObs: on_transaction_created(event) (senkron)
            BudgetObs->>BudgetObs: Eşik kontrolü (%80/%100), gerekirse event.add_alert()
            EventBus->>AnomalyObs: on_transaction_created(event) (senkron)
            AnomalyObs->>AnomalyObs: Anomali kontrolü, gerekirse event.add_alert()
            EventBus-->>TxService: Yayın tamamlandı (event.alerts güncel)
            TxService-->>Router: TransactionResponse (transaction + event.alerts)
            Router-->>UI: 201 Created
            UI-->>User: Kayıt onayı ve varsa bütçe/anomali uyarılarını gösterir
        else Kullanıcı iptal eder veya tutar ayrıştırılamaz
            User->>UI: Önizlemeyi iptal eder / metni düzeltir
            Note over UI,TxRepo: TransactionRepository.save() hiçbir şekilde çağrılmaz
        end
    end
```

### Adım Açıklaması (`UC-03`)
1. **Kimlik ve KVKK `ai_enabled` Kontrolü:** `FastAPI Router` JWT doğrulamasını yapar (`NFR-01`); `AIService`, `UserRepository` üzerinden kullanıcının `ai_enabled` ve `timezone` bilgisini okur (`NFR-08`). `ai_enabled = false` ise `GeminiProvider` hiç çağrılmaz ve kullanıcı manuel harcama formuna (`UC-02`) yönlendirilir.
2. **Zaman Aşımı, Yedek Geçişi ve AI Loglama:** `GeminiProvider` `<= 10 sn` zaman aşımını uygular. Zaman aşımı veya kota hatası oluşursa `AIService` istisnayı yakalayıp `AIProviderFactory`'nin sağladığı `RuleBasedProvider` yedeğine geçer (`ADR-06`, `NFR-07`). `AIService`, her başarılı veya yedekli çağrıyı `AIUsageLogRepository` ile `AI_USAGE_LOG` tablosuna kaydeder (`NFR-09`).
3. **Zorunlu Önizleme ve Onay:** Ayrıştırılan alanlar veritabanına yazılmadan kullanıcıya önizleme olarak gösterilir (`FR-05`, `NFR-06`). Kullanıcı iptal ederse veya tutar çıkarılamazsa `TransactionRepository.save()` çağrılmaz.
4. **Tür Doğrulaması, Kayıt ve Senkron Observer Bildirimi:** Onay sonrası `TransactionService`, `CategoryRepository` ile `TRANSACTION.type == CATEGORY.type` uyumunu doğrular, `TransactionFactory` ile nesneyi üretir ve `TransactionRepository` ile kaydeder. `DomainEventBus` dinleyicileri aynı istek içinde senkron çalıştırır; Observer hataları kaydı bozmaz (hata yakalanıp `core/logging.py` ile loglanır) ve üretilen uyarılar `event.alerts` üzerinden yanıtla birlikte döner.

---

## 2. Manuel Gider Ekleme ve Bütçe Aşımı Uyarısı (`UC-02`, `FR-02`, `FR-04`)

Bu diyagram; `CategoryRepository` ile tür doğrulamasını, `BudgetService`'in limitleri `BudgetRepository`'den ve harcama toplamını `TransactionRepository`'den okumasını, ayrıca Observer'ların aynı istek içinde senkron çalışıp sonuçlarını `TransactionCreatedEvent.alerts` listesine yazarak yanıtla döndürmesini gösterir (`ADR-04`).

```mermaid
sequenceDiagram
    autonumber
    actor User as Kullanıcı
    participant UI as React UI
    participant Router as FastAPI Router
    participant TxService as TransactionService
    participant CatRepo as CategoryRepository
    participant TxFactory as TransactionFactory
    participant TxRepo as TransactionRepository
    participant EventBus as DomainEventBus
    participant BudgetObs as BudgetAlertObserver
    participant BudgetSvc as BudgetService
    participant BudgetRepo as BudgetRepository
    participant AnomalyObs as AnomalyObserver

    User->>UI: Gider formu doldurur (Market, 1200 TL, EXPENSE)
    UI->>Router: POST /api/transactions (Bearer JWT, payload)
    Router->>Router: JWT ve sahiplik doğrulaması (NFR-01) + Pydantic doğrulama
    Router->>TxService: create_transaction(user_id, dto)
    TxService->>CatRepo: get_by_id(user_id, dto.category_id)
    CatRepo-->>TxService: Category (type="EXPENSE")
    TxService->>TxService: TRANSACTION.type ve CATEGORY.type uyumu doğrula
    TxService->>TxFactory: create_manual(user_id, dto)
    TxFactory-->>TxService: Transaction (amount_kurus=120000, source="MANUAL")
    TxService->>TxRepo: save(transaction)
    TxRepo-->>TxService: Kaydedilen Transaction (id atanmış)

    Note over TxService,AnomalyObs: Observer hataları kaydı bozmaz (yakalanıp loglanır); dinleyiciler aynı istek içinde senkron çalışır
    TxService->>EventBus: publish(TransactionCreatedEvent(tx, alerts=[]))

    EventBus->>BudgetObs: on_transaction_created(event)
    BudgetObs->>BudgetSvc: check_budget_status(user_id, category_id, year_month)
    BudgetSvc->>BudgetRepo: find_active_limits(user_id, year_month, category_id)
    BudgetRepo-->>BudgetSvc: Aktif genel/kategori Budget limitleri
    BudgetSvc->>TxRepo: sum_monthly_expense(user_id, year_month, category_id)
    TxRepo-->>BudgetSvc: Aylık toplam harcama (kuruş)
    BudgetSvc-->>BudgetObs: "Market bütçesinin %85'ine ulaşıldı" (veya %100 aşım)
    BudgetObs->>BudgetObs: event.add_alert(budget_warning)

    EventBus->>AnomalyObs: on_transaction_created(event)
    AnomalyObs->>TxRepo: find_by_user(user_id, last_90_days)
    TxRepo-->>AnomalyObs: Geçmiş harcama listesi
    AnomalyObs->>AnomalyObs: AnomalyStrategy değerlendirmesi (eşik aşılırsa event.add_alert())

    EventBus-->>TxService: Tüm dinleyiciler tamamlandı (event.alerts güncel)
    TxService-->>Router: TransactionResponse (transaction, alerts=event.alerts)
    Router-->>UI: 201 Created (JSON: transaction + alerts[])
    UI-->>User: İşlem kaydedildi bildirimi + %80/%100 bütçe uyarı rozeti gösterilir
```

### Adım Açıklaması (`UC-02`, `FR-04`)
1. **Kimlik, Kategori Türü Doğrulaması ve Üretim:** `FastAPI Router` JWT/sahiplik ve şema doğrulamasını tamamlar. `TransactionService`, `CategoryRepository` üzerinden ilgili kategoriyi okuyarak `TRANSACTION.type == CATEGORY.type` uyumunu doğrular ve `TransactionFactory` aracılığıyla kuruş tabanlı `Transaction` nesnesini üretir (`FR-02`, `FR-03`).
2. **Kalıcı Kayıt:** `TransactionRepository`, yeni gideri SQLite'a kaydeder; bu noktadan sonra çekirdek CRUD işlemi kalıcı hale gelmiştir.
3. **Senkron Observer Değerlendirmesi ve `alerts` Listesi:** `DomainEventBus`, `TransactionCreatedEvent(tx, alerts=[])` nesnesini aynı istek içinde senkron olarak `BudgetAlertObserver` ve `AnomalyObserver`'a iletir. `BudgetAlertObserver` adına çalışan `BudgetService`, aylık bütçe limitini `BudgetRepository`'den, ilgili ayın harcama toplamını ise `TransactionRepository`'den okur ve `%80`/`%100` eşiği aşıldıysa uyarıyı `event.alerts` listesine ekler. Observer hataları kaydı bozmaz; olası bir istisna yakalanıp `core/logging.py` ile loglanır.
4. **Yanıtın Döndürülmesi:** Dinleyiciler senkron tamamlandığı için `TransactionService`, dolu `event.alerts` listesini `TransactionResponse` içine ekleyerek `201 Created` yanıtıyla `React UI`'a döndürür ve arayüzde görsel bütçe aşımı uyarısı gösterilir (`FR-04`, `NFR-05`).
