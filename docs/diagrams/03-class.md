# Sınıf Diyagramı (Class Diagram) ve Tasarım Deseni Eşlemesi

**Proje:** Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi  
**Referans Belgeler:** [SRS.md](../SRS.md), [ARCHITECTURE.md](../ARCHITECTURE.md), [02-er.md](02-er.md)  
**Karşılanan Gereksinimler:**
- **Fonksiyonel Gereksinimler:** `FR-02`, `FR-03`, `FR-04`, `FR-05`, `FR-06`, `FR-07`, `FR-08`, `FR-09`, `FR-10`
- **Fonksiyonel Olmayan Gereksinimler:** `NFR-01`, `NFR-02`, `NFR-03`, `NFR-04`, `NFR-05`, `NFR-07`, `NFR-08`, `NFR-09`

---

## 1. Sınıf Diyagramı

Aşağıdaki diyagram, sistemin çekirdek servislerini, soyut veri erişim katmanını (`Repository`), strateji arayüzlerini (`Strategy`), nesne fabrikalarını (`Factory`), olay tabanlı bildirim yapısını (`Observer`) ve alan modellerini gösterir.

- Tüm `Service` sınıfları somut sınıflara değil soyut arayüzlere bağımlıdır (**DIP**).
- `GeminiProvider`, yedek sağlayıcıyı (`RuleBasedProvider`) bilmez; yedeğe düşme kararını `AIService`, `AIProviderFactory` üzerinden aldığı ana ve yedek sağlayıcılarla kendisi yönetir (`ADR-06`).

```mermaid
classDiagram
    direction TB

    %% --- Alan Modelleri (Domain Models) ---
    class User {
        +int id
        +str email
        +str password_hash
        +bool ai_enabled
        +str timezone
    }

    class Category {
        +int id
        +Optional~int~ user_id
        +str name
        +str type
        +bool is_system
    }

    class Transaction {
        +int id
        +int user_id
        +Optional~int~ category_id
        +str type
        +int amount_kurus
        +date transaction_date
        +str description
        +str source
        +bool is_anomaly
    }

    class Budget {
        +int id
        +int user_id
        +Optional~int~ category_id
        +str year_month
        +int limit_kurus
        +int warn_threshold_pct
    }

    %% --- Repository Katmanı ---
    class TransactionRepository {
        <<interface>>
        +save(tx: Transaction) Transaction
        +find_by_user(user_id: int, filters) list~Transaction~
        +sum_monthly_expense(user_id: int, year_month: str, category_id: Optional~int~) int
    }

    class SqlAlchemyTransactionRepository {
        -Session session
        +save(tx: Transaction) Transaction
        +find_by_user(user_id: int, filters) list~Transaction~
        +sum_monthly_expense(user_id: int, year_month: str, category_id: Optional~int~) int
    }

    %% --- Strategy Katmanı ---
    class LLMProvider {
        <<interface>>
        +parse_expense(text: str, tz: str) dict
        +suggest_category(description: str, categories: list~str~) str
        +generate_savings_advice(summary: dict, question: str) str
    }

    class GeminiProvider {
        -str api_key
        -int timeout_sec
        +parse_expense(text: str, tz: str) dict
        +suggest_category(description: str, categories: list~str~) str
        +generate_savings_advice(summary: dict, question: str) str
    }

    class RuleBasedProvider {
        -dict keyword_rules
        +parse_expense(text: str, tz: str) dict
        +suggest_category(description: str, categories: list~str~) str
        +generate_savings_advice(summary: dict, question: str) str
    }

    class ForecastStrategy {
        <<interface>>
        +predict_month_end(history: list~Transaction~) int
    }

    class MovingAverageForecastStrategy {
        +predict_month_end(history: list~Transaction~) int
    }

    class AnomalyStrategy {
        <<interface>>
        +evaluate(tx: Transaction, history: list~Transaction~) tuple~bool, str~
    }

    class ZScoreAnomalyStrategy {
        -float threshold_sigma
        +evaluate(tx: Transaction, history: list~Transaction~) tuple~bool, str~
    }

    %% --- Factory Katmanı ---
    class TransactionFactory {
        +create_manual(user_id: int, dto) Transaction
        +create_from_nlp(user_id: int, parsed_dto) Transaction
    }

    class AIProviderFactory {
        +create_primary() LLMProvider
        +create_fallback() LLMProvider
    }

    %% --- Observer Katmanı ---
    class TransactionCreatedEvent {
        +Transaction transaction
        +int user_id
        +list~str~ alerts
        +add_alert(message: str) void
    }

    class TransactionObserver {
        <<interface>>
        +on_transaction_created(event: TransactionCreatedEvent) void
    }

    class DomainEventBus {
        -list~TransactionObserver~ observers
        +subscribe(observer: TransactionObserver) void
        +publish(event: TransactionCreatedEvent) void
    }

    class BudgetAlertObserver {
        -BudgetService budget_service
        +on_transaction_created(event: TransactionCreatedEvent) void
    }

    class AnomalyObserver {
        -AnomalyStrategy anomaly_strategy
        -TransactionRepository tx_repo
        +on_transaction_created(event: TransactionCreatedEvent) void
    }

    %% --- Servis Katmanı ---
    class TransactionService {
        -TransactionRepository tx_repo
        -TransactionFactory tx_factory
        -DomainEventBus event_bus
        -AIService ai_service
        +create_transaction(user_id: int, dto) tuple~Transaction, list~str~~
        +parse_natural_language(user_id: int, text: str) dict
    }

    class BudgetService {
        -TransactionRepository tx_repo
        +check_budget_status(user_id: int, category_id: Optional~int~, year_month: str) Optional~str~
    }

    class AIService {
        -LLMProvider primary_provider
        -LLMProvider fallback_provider
        +parse_expense(user: User, text: str) dict
        +suggest_category(user: User, description: str, categories: list~str~) str
        +chat_savings(user: User, summary: dict, question: str) str
    }

    class ReportService {
        -TransactionRepository tx_repo
        -ForecastStrategy forecast_strategy
        -AnomalyStrategy anomaly_strategy
        +get_period_report(user_id: int, start_date: date, end_date: date) dict
        +get_month_forecast(user_id: int) dict
    }

    %% --- Gerçekleme (Realization) İlişkileri ---
    TransactionRepository <|.. SqlAlchemyTransactionRepository
    LLMProvider <|.. GeminiProvider
    LLMProvider <|.. RuleBasedProvider
    ForecastStrategy <|.. MovingAverageForecastStrategy
    AnomalyStrategy <|.. ZScoreAnomalyStrategy
    TransactionObserver <|.. BudgetAlertObserver
    TransactionObserver <|.. AnomalyObserver

    %% --- Servis Bağımlılıkları (Soyut Arayüzlere - DIP) ---
    TransactionService --> TransactionRepository : uses
    TransactionService --> TransactionFactory : creates via
    TransactionService --> DomainEventBus : publishes to
    TransactionService --> AIService : delegates AI
    TransactionService ..> TransactionCreatedEvent : emits

    BudgetService --> TransactionRepository : queries totals
    BudgetService ..> Budget : manages

    AIService --> LLMProvider : primary & fallback
    AIService ..> AIProviderFactory : obtains providers
    AIService ..> User : checks ai_enabled

    ReportService --> TransactionRepository : queries history
    ReportService --> ForecastStrategy : forecasts via
    ReportService --> AnomalyStrategy : detects via

    %% --- Factory İlişkileri ---
    TransactionFactory ..> Transaction : instantiates
    AIProviderFactory ..> LLMProvider : returns
    AIProviderFactory ..> GeminiProvider : instantiates
    AIProviderFactory ..> RuleBasedProvider : instantiates

    %% --- Observer İlişkileri ---
    DomainEventBus o-- TransactionObserver : notifies
    DomainEventBus ..> TransactionCreatedEvent : dispatches
    TransactionObserver ..> TransactionCreatedEvent : reads/appends alerts
    BudgetAlertObserver --> BudgetService : evaluates limits
    AnomalyObserver --> AnomalyStrategy : evaluates via
    AnomalyObserver --> TransactionRepository : reads history

    %% --- Alan Modeli İlişkileri ---
    User "1" --> "0..*" Transaction : owns
    User "1" --> "0..*" Category : owns custom
    User "1" --> "0..*" Budget : defines
    Category "0..1" <-- "0..*" Transaction : classifies
    Category "0..1" <-- "0..*" Budget : scopes
```

---

## 2. Hangi Sınıf Hangi Deseni ve SOLID İlkesini Gösteriyor?

| Sınıf / Arayüz | Tasarım Deseni | SOLID İlkesi | Rolü ve Mimari Gerekçesi |
| :--- | :--- | :--- | :--- |
| `TransactionRepository`, `SqlAlchemyTransactionRepository` | **Repository** | **SRP, DIP** | Veri erişim sorgularını iş mantığından ayırır; servisler soyut `TransactionRepository` arayüzüne bağlı kalarak bellek içi/sahte depolarla izole test edilebilir (`NFR-02`, `NFR-04`). |
| `LLMProvider`, `GeminiProvider`, `RuleBasedProvider` | **Strategy** | **OCP, DIP, LSP** | Harici LLM çağrısı ile kural tabanlı yedek davranışı aynı soyut sözleşme altında değiştirilebilir kılar; `GeminiProvider` yedeği bilmez, yeni bir LLM sağlayıcısı mevcut kodu bozmadan eklenir (`NFR-02`, `NFR-07`). |
| `ForecastStrategy`, `MovingAverageForecastStrategy` | **Strategy** | **OCP, DIP** | Aylık harcama tahmin algoritmasını (`FR-07`) `ReportService`'ten ayırır; ileride regresyon veya mevsimsel tahmin algoritması kolayca takılabilir. |
| `AnomalyStrategy`, `ZScoreAnomalyStrategy` | **Strategy** | **OCP, DIP** | Olağan dışı harcama eşiği hesaplamasını (`FR-08`) soyutlar; hem `ReportService` hem `AnomalyObserver` aynı arayüzü kullanır. |
| `TransactionFactory` | **Factory** | **SRP, OCP** | Manuel (`FR-02`) ve doğal dil (`FR-05`) kaynaklı `Transaction` üretimini, pozitif tutar (`amount_kurus > 0`) ve `Europe/Istanbul` tarih çözümleme kurallarını tek merkezde toplar. |
| `AIProviderFactory` | **Factory** | **SRP, OCP, DIP** | Konfigürasyona göre ana (`GeminiProvider`) ve yedek (`RuleBasedProvider`) sağlayıcıları üretip `LLMProvider` arayüzü üzerinden `AIService`'e sunar. |
| `DomainEventBus`, `TransactionObserver`, `TransactionCreatedEvent` | **Observer** | **SRP, OCP, DIP** | İşlem kaydı sonrası yan etkileri temel CRUD akışından koparır; dinleyiciler akışı bloklamadan sonuçlarını `TransactionCreatedEvent.alerts` listesine yazar (`ADR-04`). |
| `BudgetAlertObserver`, `AnomalyObserver` | **Observer** | **SRP, OCP** | Yeni gider eklendiğinde `%80`/`%100` bütçe eşiği (`FR-04`) ve anomali denetimini (`FR-08`) bağımsız olarak yürütür; yeni bir bildirim dinleyicisi `TransactionService` değiştirilmeden eklenebilir. |
| `TransactionService`, `BudgetService`, `AIService`, `ReportService` | **Service Layer (Katmanlı Mimari)** | **SRP, DIP** | Her servis tek bir iş alanından sorumludur; somut veritabanı veya AI istemcileri yerine soyut arayüzlere bağlıdır. `AIService`, zaman aşımı (`<= 10 sn`) ve `ai_enabled` (`NFR-08`) kurallarını yöneterek yedeğe düşme kararını verir. |
| `User`, `Category`, `Transaction`, `Budget` | **Domain Model** | **SRP** | Veritabanı şemasıyla uyumlu çekirdek alan verilerini (`amount_kurus`, `limit_kurus`, `is_system`, `ai_enabled`) taşır. |
