# Sıra Diyagramları (Sequence Diagrams)

**Proje:** Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi  
**Referans Belgeler:** [SRS.md](../SRS.md), [ARCHITECTURE.md](../ARCHITECTURE.md), [01-usecase.md](01-usecase.md), [03-class.md](03-class.md)  
**Karşılanan Gereksinimler:**
- **Fonksiyonel Gereksinimler:** `FR-02`, `FR-04`, `FR-05`, `FR-08`
- **Fonksiyonel Olmayan Gereksinimler:** `NFR-01`, `NFR-05`, `NFR-06`, `NFR-07`, `NFR-08`, `NFR-09`

---

## 1. Doğal Dille Harcama Ekleme (`UC-03`, `FR-05`)

Bu diyagram, serbest metnin ayrıştırılıp önizleme olarak sunulmasını, `GeminiProvider` zaman aşımına/hataya düştüğünde `AIService` tarafından `RuleBasedProvider` yedeğine geçilmesini (`ADR-06`, `NFR-07`) ve **yalnızca kullanıcı onayından sonra** `TransactionRepository`'ye kayıt yapılmasını gösterir.

```mermaid
sequenceDiagram
    autonumber
    actor User as Kullanıcı
    participant UI as React UI
    participant Router as FastAPI Router
    participant TxService as TransactionService
    participant AIService as AIService
    participant Gemini as GeminiProvider (LLMProvider)
    participant Fallback as RuleBasedProvider (LLMProvider)
    participant TxFactory as TransactionFactory
    participant Repo as TransactionRepository
    participant EventBus as DomainEventBus
    participant BudgetObs as BudgetAlertObserver
    participant AnomalyObs as AnomalyObserver

    Note over User,UI: Aşama 1: Doğal Dil Ayrıştırma ve Önizleme (Veritabanına yazma yok)
    User->>UI: "dün markette 250 TL harcadım" metnini girer
    UI->>Router: POST /api/ai/parse-transaction (Bearer JWT)
    Router->>Router: JWT ve sahiplik doğrulaması (NFR-01)
    Router->>TxService: parse_natural_language(user_id, text)
    TxService->>AIService: parse_expense(user, text)
    AIService->>AIService: user.ai_enabled kontrolü (NFR-08)

    alt Gemini API <= 10 sn içinde geçerli yanıt döner
        AIService->>Gemini: parse_expense(text, tz="Europe/Istanbul")
        Gemini-->>AIService: Structured JSON (tutar, tarih, kategori, açıklama)
        AIService->>AIService: Pydantic şema doğrulaması + AI kullanım logu (NFR-09)
    else Zaman aşımı (> 10 sn) veya API/Kota hatası (NFR-07)
        AIService->>Gemini: parse_expense(text, tz="Europe/Istanbul")
        Gemini--xAIService: TimeoutError / QuotaExceededError
        AIService->>AIService: TIMEOUT/FALLBACK logla (NFR-09)
        AIService->>Fallback: parse_expense(text, tz="Europe/Istanbul")
        Fallback-->>AIService: Kural tabanlı ayrıştırma sonucu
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
        TxService->>TxService: TRANSACTION.type ve CATEGORY.type uyumu doğrula
        TxService->>TxFactory: create_from_nlp(user_id, payload)
        TxFactory-->>TxService: Transaction (amount_kurus=25000, source="NLP")
        TxService->>Repo: save(transaction)
        Repo-->>TxService: Kaydedilen Transaction
        TxService->>EventBus: publish(TransactionCreatedEvent(tx, alerts=[]))
        EventBus->>BudgetObs: on_transaction_created(event)
        BudgetObs->>BudgetObs: Eşik kontrolü (%80/%100), gerekirse event.add_alert()
        EventBus->>AnomalyObs: on_transaction_created(event)
        AnomalyObs->>AnomalyObs: Anomali kontrolü, gerekirse event.add_alert()
        EventBus-->>TxService: Yayın tamamlandı (event.alerts dolu olabilir)
        TxService-->>Router: TransactionResponse (transaction + event.alerts)
        Router-->>UI: 201 Created
        UI-->>User: Kayıt onayı ve varsa bütçe/anomali uyarılarını gösterir
    else Kullanıcı iptal eder veya tutar ayrıştırılamaz
        User->>UI: Önizlemeyi iptal eder / metni düzeltir
        Note over UI,Repo: TransactionRepository.save() hiçbir şekilde çağrılmaz
    end
```

### Adım Açıklaması (`UC-03`)
1. **Kimlik ve İzin Kontrolü (Adım 1-5):** `FastAPI Router` JWT belirtecini doğrular (`NFR-01`); `AIService`, kullanıcının `ai_enabled` KVKK tercihini kontrol eder (`NFR-08`).
2. **Ana Sağlayıcı ve Yedek Geçişi (Adım 6-13):** `AIService`, `AIProviderFactory`'den aldığı ana `GeminiProvider`'ı `<= 10 sn` zaman aşımıyla çağırır. Zaman aşımı veya kota hatası oluşursa yedeğe düşme kararını `AIService` vererek `RuleBasedProvider`'a geçer ve durumu loglar (`NFR-07`, `NFR-09`).
3. **Zorunlu Önizleme ve Onay (Adım 14-18):** Ayrıştırılan alanlar veritabanına yazılmadan kullanıcıya önizleme olarak sunulur (`FR-05`, `NFR-06`). Kullanıcı iptal ederse veya tutar çıkarılamazsa `TransactionRepository` hiç çağrılmaz.
4. **Üretim, Kayıt ve Olay Bildirimi (Adım 19-30):** Onay sonrasında `TransactionFactory` pozitif kuruş tutarıyla `Transaction` nesnesini üretir, `TransactionRepository` kaydeder ve `DomainEventBus` üzerinden `BudgetAlertObserver` ile `AnomalyObserver` bloklamadan çalışarak uyarılarını `event.alerts` listesine yazar.

---

## 2. Manuel Gider Ekleme ve Bütçe Aşımı Uyarısı (`UC-02`, `FR-02`, `FR-04`)

Bu diyagram, manuel gider kaydında `Observer` dinleyicilerinin çekirdek CRUD akışını bloklamadan sonuçlarını `TransactionCreatedEvent.alerts` listesine yazmasını ve `TransactionService`'in bu uyarıları HTTP yanıtıyla birlikte kullanıcıya döndürmesini gösterir (`ADR-04`).

```mermaid
sequenceDiagram
    autonumber
    actor User as Kullanıcı
    participant UI as React UI
    participant Router as FastAPI Router
    participant TxService as TransactionService
    participant TxFactory as TransactionFactory
    participant Repo as TransactionRepository
    participant EventBus as DomainEventBus
    participant BudgetObs as BudgetAlertObserver
    participant BudgetSvc as BudgetService
    participant AnomalyObs as AnomalyObserver

    User->>UI: Gider formu doldurur (Market, 1200 TL, EXPENSE)
    UI->>Router: POST /api/transactions (Bearer JWT, payload)
    Router->>Router: JWT ve sahiplik doğrulaması (NFR-01) + Pydantic doğrulama
    Router->>TxService: create_transaction(user_id, dto)
    TxService->>TxService: TRANSACTION.type ve CATEGORY.type uyumu doğrula
    TxService->>TxFactory: create_manual(user_id, dto)
    TxFactory-->>TxService: Transaction (amount_kurus=120000, source="MANUAL")
    TxService->>Repo: save(transaction)
    Repo-->>TxService: Kaydedilen Transaction (id atanmış)

    Note over TxService,AnomalyObs: Olay Yayınlama: Observer'lar çekirdek kaydı bloklamaz, event.alerts listesine yazar
    TxService->>EventBus: publish(TransactionCreatedEvent(tx, alerts=[]))

    EventBus->>BudgetObs: on_transaction_created(event)
    BudgetObs->>BudgetSvc: check_budget_status(user_id, category_id, year_month)
    BudgetSvc->>Repo: sum_monthly_expense(user_id, year_month, category_id)
    Repo-->>BudgetSvc: Aylık toplam tutar (kuruş)
    BudgetSvc-->>BudgetObs: "Market bütçesinin %85'ine ulaşıldı" (veya %100 aşım)
    BudgetObs->>BudgetObs: event.add_alert(budget_warning)

    EventBus->>AnomalyObs: on_transaction_created(event)
    AnomalyObs->>Repo: find_by_user(user_id, last_90_days)
    Repo-->>AnomalyObs: Geçmiş harcama listesi
    AnomalyObs->>AnomalyObs: AnomalyStrategy değerlendirmesi (eşik aşılırsa event.add_alert())

    EventBus-->>TxService: Tüm dinleyiciler tamamlandı (event.alerts güncel)
    TxService-->>Router: TransactionResponse (transaction, alerts=event.alerts)
    Router-->>UI: 201 Created (JSON: transaction + alerts[])
    UI-->>User: İşlem kaydedildi bildirimi + %80/%100 bütçe uyarı rozeti gösterilir
```

### Adım Açıklaması (`UC-02`, `FR-04`)
1. **Doğrulama ve Nesne Üretimi (Adım 1-7):** `FastAPI Router` JWT/sahiplik ve şema doğrulamasını tamamlar. `TransactionService`, kategori-işlem tür uyumunu kontrol edip `TransactionFactory` aracılığıyla kuruş tabanlı `Transaction` nesnesini üretir (`FR-02`).
2. **Kalıcı Kayıt (Adım 8-9):** `TransactionRepository`, yeni gideri SQLite'a kaydeder; bu aşamadan sonra temel CRUD işlemi başarıyla tamamlanmıştır.
3. **Observer Değerlendirmesi ve `alerts` Listesi (Adım 10-19):** `DomainEventBus`, `TransactionCreatedEvent(tx, alerts=[])` nesnesini `BudgetAlertObserver` ve `AnomalyObserver`'a iletir. `BudgetAlertObserver`, `BudgetService` üzerinden aylık toplamı kontrol ederek `%80` veya `%100` eşiği aşıldıysa uyarı mesajını `event.alerts` listesine ekler; `AnomalyObserver` da benzer şekilde anomali varsa uyarısını aynı listeye yazar.
4. **Yanıtın Döndürülmesi (Adım 20-23):** `TransactionService`, `event.alerts` listesini `TransactionResponse` içine ekleyerek `201 Created` yanıtıyla `React UI`'a iletir; arayüzde görsel bütçe aşımı uyarısı gösterilir (`FR-04`, `NFR-05`).
