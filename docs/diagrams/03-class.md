# Sınıf Diyagramları (Class Diagrams) ve Tasarım Deseni Eşlemesi

**Proje:** Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi  
**Referans Belgeler:** [SRS.md](../SRS.md), [ARCHITECTURE.md](../ARCHITECTURE.md), [02-er.md](02-er.md)  
**Karşılanan Gereksinimler:**
- **Fonksiyonel Gereksinimler:** `FR-02`, `FR-03`, `FR-04`, `FR-05`, `FR-06`, `FR-07`, `FR-08`, `FR-09`, `FR-10`
- **Fonksiyonel Olmayan Gereksinimler:** `NFR-01`, `NFR-02`, `NFR-03`, `NFR-04`, `NFR-05`, `NFR-07`, `NFR-08`, `NFR-09`

---

## Genel Bakış

Okunabilirliği korumak için sınıf mimarisi dört odaklanmış alt diyagrama bölünmüştür:
- **(a) Servisler ve Repository'ler:** Çekirdek servislerin soyut depo arayüzleriyle (**DIP**) ilişkisi ve SQLAlchemy gerçeklemeleri.
- **(b) AI (`LLMProvider`, `Strategy`, `Factory`):** Sağlayıcı üretimi, zaman aşımı/yedek ayrımı (`GeminiProvider` zaman aşımını uygular; `AIService` istisnayı yakalayıp yedeğe geçer) ve tahmin/anomali stratejileri.
- **(c) `Observer`, `DomainEventBus` ve Olay Akışı:** İşlem sonrası bütçe/anomali bildirimlerinin senkron ve hata-izole yürütülmesi.
- **(d) Alan Modelleri:** [02-er.md](02-er.md) veritabanı şemasıyla birebir uyumlu `User`, `Category`, `Transaction`, `Budget` ve `AIUsageLog` sınıfları ile aralarındaki kardinaliteler.

---

## 1. (a) Servisler ve Repository'ler

### (a.1) Servisler ve Soyut Repository Arayüzleri

```mermaid
classDiagram
    direction TB

    class TransactionService {
        -TransactionRepository tx_repo
        -CategoryRepository category_repo
        -TransactionFactory tx_factory
        -AIService ai_service
        +create_transaction(user_id: int, dto) tuple~Transaction, list~str~~
        +parse_natural_language(user_id: int, text: str) dict
    }

    class BudgetService {
        -BudgetRepository budget_repo
        -TransactionRepository tx_repo
        +check_budget_status(user_id: int, category_id: Optional~int~, year_month: str) Optional~str~
    }

    class AIService {
        -UserRepository user_repo
        -AIUsageLogRepository log_repo
        +parse_expense(user_id: int, text: str) dict
        +suggest_category(user_id: int, description: str, categories: list~str~) str
        +chat_savings(user_id: int, summary: dict, question: str) str
    }

    class ReportService {
        -TransactionRepository tx_repo
        -CategoryRepository category_repo
        +get_period_report(user_id: int, start_date: date, end_date: date) dict
        +get_month_forecast(user_id: int) dict
    }

    class TransactionFactory {
        +create_manual(user_id: int, dto) Transaction
        +create_from_nlp(user_id: int, parsed_dto) Transaction
    }

    class TransactionRepository {
        <<interface>>
        +save(tx: Transaction) Transaction
        +find_by_user(user_id: int, filters) list~Transaction~
        +sum_monthly_expense(user_id: int, year_month: str, category_id: Optional~int~) int
    }

    class BudgetRepository {
        <<interface>>
        +find_active_limits(user_id: int, year_month: str, category_id: Optional~int~) list~Budget~
        +save(budget: Budget) Budget
    }

    class CategoryRepository {
        <<interface>>
        +get_by_id(user_id: int, category_id: int) Optional~Category~
        +list_for_user(user_id: int) list~Category~
    }

    class UserRepository {
        <<interface>>
        +get_by_id(user_id: int) Optional~User~
        +get_by_email(email: str) Optional~User~
    }

    class AIUsageLogRepository {
        <<interface>>
        +save(log: AIUsageLog) AIUsageLog
    }

    TransactionService --> TransactionRepository : persists
    TransactionService --> CategoryRepository : validates type match
    TransactionService --> TransactionFactory : creates Transaction
    TransactionService --> AIService : delegates AI

    BudgetService --> BudgetRepository : reads limits
    BudgetService --> TransactionRepository : reads totals

    AIService --> UserRepository : checks ai_enabled & tz
    AIService --> AIUsageLogRepository : records AI_USAGE_LOG

    ReportService --> TransactionRepository : queries history
    ReportService --> CategoryRepository : maps labels
```

### (a.2) Repository SQLAlchemy Gerçeklemeleri

```mermaid
classDiagram
    direction TB

    %% Gerçekleme (Realization)
    class TransactionRepository {
        <<interface>>
    }
    class BudgetRepository {
        <<interface>>
    }
    class CategoryRepository {
        <<interface>>
    }
    class UserRepository {
        <<interface>>
    }
    class AIUsageLogRepository {
        <<interface>>
    }

    note for TransactionRepository "tanım (a.1)'de"
    note for BudgetRepository "tanım (a.1)'de"
    note for CategoryRepository "tanım (a.1)'de"
    note for UserRepository "tanım (a.1)'de"
    note for AIUsageLogRepository "tanım (a.1)'de"

    class SqlAlchemyTransactionRepository {
        -Session session
    }
    class SqlAlchemyBudgetRepository {
        -Session session
    }
    class SqlAlchemyCategoryRepository {
        -Session session
    }
    class SqlAlchemyUserRepository {
        -Session session
    }
    class SqlAlchemyAIUsageLogRepository {
        -Session session
    }

    TransactionRepository <|.. SqlAlchemyTransactionRepository
    BudgetRepository <|.. SqlAlchemyBudgetRepository
    CategoryRepository <|.. SqlAlchemyCategoryRepository
    UserRepository <|.. SqlAlchemyUserRepository
    AIUsageLogRepository <|.. SqlAlchemyAIUsageLogRepository
```

---

## 2. (b) AI: `LLMProvider`, `Strategy` ve `Factory`

`GeminiProvider` zaman aşımını (`<= 10 sn`) uygular ve yedek sağlayıcıyı bilmez. `AIService`, `AIProviderFactory` üzerinden ana ve yedek sağlayıcıyı alır; zaman aşımı veya hata istisnasını yakalayarak `RuleBasedProvider` yedeğine geçer ve her çağrıyı `AIUsageLogRepository` ile kaydeder.

```mermaid
classDiagram
    direction TB

    class AIService {
        -LLMProvider primary_provider
        -LLMProvider fallback_provider
        -AIUsageLogRepository log_repo
        +parse_expense(user_id: int, text: str) dict
        +suggest_category(user_id: int, description: str, categories: list~str~) str
        +chat_savings(user_id: int, summary: dict, question: str) str
    }

    class AIUsageLogRepository {
        <<interface>>
    }
    note for AIUsageLogRepository "tanım (a.1)'de"

    class AIProviderFactory {
        +create_primary() LLMProvider
        +create_fallback() LLMProvider
    }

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

    LLMProvider <|.. GeminiProvider
    LLMProvider <|.. RuleBasedProvider
    ForecastStrategy <|.. MovingAverageForecastStrategy
    AnomalyStrategy <|.. ZScoreAnomalyStrategy

    AIService --> LLMProvider : primary & fallback
    AIService ..> AIProviderFactory : obtains providers
    AIService --> AIUsageLogRepository : logs usage/errors

    AIProviderFactory ..> LLMProvider : returns
    AIProviderFactory ..> GeminiProvider : instantiates
    AIProviderFactory ..> RuleBasedProvider : instantiates
```

---

## 3. (c) `Observer`, `DomainEventBus` ve Olay Akışı

Dinleyiciler aynı istek içinde senkron çalışır ve uyarılarını `TransactionCreatedEvent.alerts` listesine yazar; böylece sonuçlar HTTP yanıtıyla birlikte döner. Herhangi bir Observer içinde oluşan istisna `DomainEventBus` tarafından yakalanıp `core/logging.py` ile loglanır, ana işlem kaydını bozmaz.

```mermaid
classDiagram
    direction TB

    class TransactionService
    note for TransactionService "tanım (a.1)'de"

    class BudgetService
    note for BudgetService "tanım (a.1)'de"

    class AnomalyStrategy {
        <<interface>>
    }
    note for AnomalyStrategy "tanım (b)'de"

    class TransactionRepository {
        <<interface>>
        +find_by_user(user_id: int, filters) list~Transaction~
        +save(tx: Transaction) Transaction
    }
    note for TransactionRepository "tam tanım (a.1)'de"

    class DomainEventBus {
        -list~TransactionObserver~ observers
        +subscribe(observer: TransactionObserver) void
        +publish(event: TransactionCreatedEvent) void
    }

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

    class BudgetAlertObserver {
        -BudgetService budget_service
        +on_transaction_created(event: TransactionCreatedEvent) void
    }

    class AnomalyObserver {
        -AnomalyStrategy anomaly_strategy
        -TransactionRepository tx_repo
        +on_transaction_created(event: TransactionCreatedEvent) void
    }

    TransactionObserver <|.. BudgetAlertObserver
    TransactionObserver <|.. AnomalyObserver

    TransactionService --> DomainEventBus : publishes to
    TransactionService ..> TransactionCreatedEvent : creates
    DomainEventBus o-- TransactionObserver : notifies synchronously
    DomainEventBus ..> TransactionCreatedEvent : dispatches
    TransactionObserver ..> TransactionCreatedEvent : appends alerts

    BudgetAlertObserver --> BudgetService : checks %80/%100 limits
    AnomalyObserver --> AnomalyStrategy : evaluates anomaly
    AnomalyObserver --> TransactionRepository : reads history & saves is_anomaly
```

---

## 4. (d) Alan Modelleri

Aşağıdaki alan modelleri [02-er.md](02-er.md) şemasındaki tüm sütun ve ilişkilerle birebir uyumludur.

```mermaid
classDiagram
    direction TB

    class User {
        +int id
        +str email
        +str password_hash
        +str full_name
        +bool ai_enabled
        +str timezone
        +datetime created_at
        +datetime updated_at
    }

    class Category {
        +int id
        +Optional~int~ user_id
        +str name
        +str type
        +bool is_system
        +datetime created_at
    }

    class Transaction {
        +int id
        +int user_id
        +Optional~int~ category_id
        +str type
        +int amount_kurus
        +str currency
        +date transaction_date
        +str description
        +str source
        +bool is_anomaly
        +Optional~str~ anomaly_reason
        +datetime created_at
        +datetime updated_at
    }

    class Budget {
        +int id
        +int user_id
        +Optional~int~ category_id
        +str year_month
        +int limit_kurus
        +int warn_threshold_pct
        +datetime created_at
        +datetime updated_at
    }

    class AIUsageLog {
        +int id
        +Optional~int~ user_id
        +str feature
        +str provider
        +Optional~str~ model_name
        +int prompt_tokens
        +int completion_tokens
        +int latency_ms
        +str status
        +Optional~str~ error_code
        +datetime created_at
    }

    User "1" --> "0..*" Transaction : records
    User "1" --> "0..*" Category : owns custom
    User "1" --> "0..*" Budget : defines
    User "1" --> "0..*" AIUsageLog : triggers
    Category "0..1" <-- "0..*" Transaction : classifies
    Category "0..1" <-- "0..*" Budget : scopes
```

---

## 5. Hangi Sınıf Hangi Deseni ve SOLID İlkesini Gösteriyor?

| Sınıf / Arayüz | Tasarım Deseni | SOLID İlkesi | Rolü ve Mimari Gerekçesi |
| :--- | :--- | :--- | :--- |
| `TransactionRepository`, `BudgetRepository`, `CategoryRepository`, `UserRepository`, `AIUsageLogRepository` ve `SqlAlchemy*` gerçeklemeleri | **Repository** | **SRP, DIP** | Veri erişim sorgularını iş mantığından ayırır; servisler soyut depo arayüzlerine bağlı kalarak bellek içi/sahte depolarla izole test edilebilir (`NFR-02`, `NFR-04`). |
| `LLMProvider`, `GeminiProvider`, `RuleBasedProvider` | **Strategy** | **OCP, DIP, LSP** | Harici LLM çağrısı ile kural tabanlı yedek davranışı aynı soyut sözleşme altında değiştirilebilir kılar; `GeminiProvider` zaman aşımını uygular ancak yedeği bilmez (`NFR-02`, `NFR-07`). |
| `ForecastStrategy`, `MovingAverageForecastStrategy` | **Strategy** | **OCP, DIP** | Aylık harcama tahmin algoritmasını (`FR-07`) `ReportService`'ten ayırır; yeni tahmin algoritmaları mevcut kodu değiştirmeden eklenir. |
| `AnomalyStrategy`, `ZScoreAnomalyStrategy` | **Strategy** | **OCP, DIP** | Olağan dışı harcama eşiği hesaplamasını (`FR-08`) soyutlar; hem `ReportService` hem `AnomalyObserver` aynı arayüzü kullanır. |
| `TransactionFactory` | **Factory** | **SRP, OCP** | Manuel (`FR-02`) ve doğal dil (`FR-05`) kaynaklı `Transaction` üretimini, pozitif tutar (`amount_kurus > 0`) ve `Europe/Istanbul` tarih çözümleme kurallarını tek merkezde toplar. |
| `AIProviderFactory` | **Factory** | **SRP, OCP, DIP** | Konfigürasyona göre ana (`GeminiProvider`) ve yedek (`RuleBasedProvider`) sağlayıcıları üretip `LLMProvider` arayüzü üzerinden `AIService`'e sunar. |
| `DomainEventBus`, `TransactionObserver`, `TransactionCreatedEvent` | **Observer** | **SRP, OCP, DIP** | İşlem kaydı sonrası yan etkileri temel CRUD akışından koparır. Observer hataları kaydı bozmaz; hata yakalanıp loglanır. Dinleyiciler aynı istek içinde senkron çalışır, böylece sonuçlar `alerts` listesiyle yanıtla birlikte döner (`ADR-04`). |
| `BudgetAlertObserver`, `AnomalyObserver` | **Observer** | **SRP, OCP** | Yeni gider eklendiğinde `%80`/`%100` bütçe eşiği (`FR-04`) ve anomali denetimini (`FR-08`) bağımsız olarak yürütür; yeni bir dinleyici `TransactionService` değiştirilmeden eklenebilir. |
| `TransactionService`, `BudgetService`, `AIService`, `ReportService` | **Service Layer (Katmanlı Mimari)** | **SRP, DIP** | Her servis tek bir iş alanından sorumludur; somut veritabanı veya AI istemcileri yerine soyut arayüzlere bağlıdır. `AIService`, zaman aşımı/hata istisnasını yakalayıp yedek sağlayıcıya geçer ve `AIUsageLogRepository` ile kullanım kaydı tutar. |
| `User`, `Category`, `Transaction`, `Budget`, `AIUsageLog` | **Domain Model** | **SRP** | [02-er.md](02-er.md) veritabanı şemasıyla uyumlu çekirdek alan verilerini taşır. |

> **Not (ISP):** `LLMProvider` üç AI işlemini tek arayüzde toplar; hepsi aynı sağlayıcıya ait olduğu için şimdilik böyle bırakıldı, büyürse ISP gereği ayrılır.
