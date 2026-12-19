# Yazılım Tasarım İlkeleri Denetimi (Principles Audit)

Bu belge, **Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi** kod tabanının **SOLID (5 ilke)**, **DRY**, **KISS**, **YAGNI**, **Low Coupling** ve **High Cohesion** ilkeleri açısından gerçek koda dayalı, dürüst denetimini içerir. Her ilke için kodda gerçekten bulunan güçlü örneklerin yanında uymayan veya iyileştirmeye açık zayıf noktalar da açıkça belirtilmiştir.

---

## 1. SOLID İlkeleri

### 1.1 Tek Sorumluluk İlkesi (SRP — Single Responsibility Principle)
- **Tanım:** Bir sınıf veya modülün değişmek için yalnızca tek bir nedeni, yani tek bir odaklanmış sorumluluğu olmalıdır.
- **Gerçek Kod Örneği:**
  - `backend/app/api/routers/transaction_router.py` (`create_transaction`, `list_transactions`, `get_transaction`, `update_transaction`, `delete_transaction`)
  - `backend/app/services/transaction_service.py` (`TransactionService`)
  - `backend/app/services/transaction_factory.py` (`TransactionFactory`)
  - `backend/app/repositories/transaction_repository.py` (`SqlAlchemyTransactionRepository`)
  - `backend/app/observers/budget_alert_observer.py` (`BudgetAlertObserver`) ve `backend/app/observers/anomaly_observer.py` (`AnomalyObserver`)
- **Neden Uyuyor:** HTTP istek/yanıt ve durum kodu dönüşümü router katmanında, işlem CRUD iş kuralları `TransactionService`'te, tutar/tarih doğrulama ve kuruş dönüşümü `TransactionFactory`'de, SQL sorguları `SqlAlchemyTransactionRepository`'de, işlem sonrası bütçe ve anomali kontrolleri ise ayrı gözlemci sınıflarında izole edilmiştir. Bir katmandaki değişiklik (ör. HTTP durum kodu veya bütçe eşik mesajı) diğer katmanların sorumluluk alanına taşmaz.
- **Uymayan veya Zayıf Yer:** `backend/app/services/ai/ai_service.py` içindeki `AIService.parse_transaction` metodu tek başına KVKK (`ai_enabled`) denetimi, PII maskeleme (`mask_pii` aynı modülde yer alır), birincil sağlayıcı çağrısı, zaman aşımı/hata yakalama, yedek sağlayıcıya düşme, `AI_USAGE_LOG` kaydı ve kategori eşleme adımlarını birlikte yürütmektedir. Benzer şekilde `backend/app/services/budget_service.py` (`BudgetService`) hem bütçe CRUD yönetimini hem de aylık harcama gerçekleşme/eşik uyarı hesaplamasını aynı sınıfta toplar.

---

### 1.2 Açık/Kapalı İlkesi (OCP — Open/Closed Principle)
- **Tanım:** Yazılım bileşenleri yeni davranış eklemeye açık, ancak mevcut çalışan kodu değiştirmeye kapalı olmalıdır.
- **Gerçek Kod Örneği:**
  - `backend/app/observers/event_bus.py` (`DomainEventBus`, `TransactionObserver`)
  - `backend/app/services/analytics/forecast_strategy.py` (`ForecastStrategy`, `MovingAverageForecastStrategy`)
  - `backend/app/services/analytics/anomaly_strategy.py` (`AnomalyStrategy`, `ZScoreAnomalyStrategy`)
  - `backend/app/api/dependencies.py` (`get_event_bus`, `get_forecast_strategy`, `get_anomaly_strategy`)
- **Neden Uyuyor:** Yeni bir işlem sonrası yan etki (ör. e-posta/bildirim gözlemcisi) `TransactionObserver` soyut sınıfını uygulayıp `get_event_bus` içinde `bus.subscribe(...)` ile bağlandığında `TransactionService` değiştirilmez. Yeni bir tahmin veya anomali algoritması eklendiğinde de `ReportService` ve `AnomalyObserver` akışına dokunulmadan strateji değiştirilebilir.
- **Uymayan veya Zayıf Yer:** `backend/app/services/ai/ai_service.py` içindeki `AIService.parse_transaction` metodunda `if self._primary_provider.provider_name == "rule_based":` şeklinde somut sağlayıcı adına göre dallanma yapılmakta ve `else` dalında başarı durumunda `parsed_by = "gemini"` sabit değeri atanmaktadır; yeni bir `LLMProvider` eklendiğinde `AIService` değiştirilmek zorundadır. Ayrıca `backend/app/observers/anomaly_observer.py` içindeki `AnomalyObserver.handle` metodu soyut `AnomalyStrategy` kullanmasına karşın gerekçe metnine `"(Z-skoru > 2)"` ifadesini sabit olarak yazmaktadır.

---

### 1.3 Liskov Yerine Geçme İlkesi (LSP — Liskov Substitution Principle)
- **Tanım:** Bir alt sınıf, türediği üst sınıfın veya soyut arayüzün kullanıldığı her yerde beklenen sözleşmeyi ve davranışı bozmadan onun yerine geçebilmelidir.
- **Gerçek Kod Örneği:**
  - `backend/app/services/ai/llm_provider.py` (`LLMProvider`, `ParsedExpense`)
  - `backend/app/services/ai/gemini_provider.py` (`GeminiProvider`) ve `backend/app/services/ai/rule_based_provider.py` (`RuleBasedProvider`)
  - `backend/app/services/analytics/forecast_strategy.py` (`ForecastStrategy`, `MovingAverageForecastStrategy`)
- **Neden Uyuyor:** Hem `GeminiProvider` hem `RuleBasedProvider`, `parse_expense(text, categories, today, timezone)` çağrısında aynı değişmez `ParsedExpense` veri yapısını döndürür; `MovingAverageForecastStrategy` ve birim testlerindeki sahte stratejiler `ForecastStrategy.forecast(monthly_totals_kurus) -> int` sözleşmesini bozmadan `ReportService` içinde birbirinin yerine geçebilir.
- **Uymayan veya Zayıf Yer:** `GeminiProvider.parse_expense` ve `GeminiProvider.suggest_category` ağ/şema hatalarında `AIProviderTimeoutError` veya `AIProviderError` fırlatırken `RuleBasedProvider` aynı metotlarda istisna fırlatmaz (`None` veya düşük `confidence` döner). Daha belirgini, `AIService.parse_transaction` içinde `self._primary_provider.provider_name == "rule_based"` kontrolü bulunduğu için `RuleBasedProvider` birincil sağlayıcı olarak tamamen şeffaf biçimde `GeminiProvider` yerine konmamakta, farklı bir koldan (`_run_fallback` ve `status="FALLBACK"`) çalıştırılmaktadır.

---

### 1.4 Arayüz Ayrımı İlkesi (ISP — Interface Segregation Principle)
- **Tanım:** İstemciler, kullanmadıkları metotları barındıran geniş ve şişkin arayüzlere bağımlı olmaya zorlanmamalıdır.
- **Gerçek Kod Örneği:**
  - `backend/app/repositories/user_repository.py` (`UserRepository` — 3 metot)
  - `backend/app/repositories/ai_usage_log_repository.py` (`AIUsageLogRepository` — 2 metot)
  - `backend/app/services/analytics/forecast_strategy.py` (`ForecastStrategy` — 1 metot)
  - `backend/app/services/analytics/anomaly_strategy.py` (`AnomalyStrategy` — 1 metot)
- **Neden Uyuyor:** Tüm veritabanı işlemleri tek bir genel depo arayüzüne yığılmak yerine alan bazlı küçük arayüzlere bölünmüştür (`UserRepository`, `BudgetRepository`, `AIUsageLogRepository` vb.); tahmin ve anomali stratejileri de yalnızca tek bir soyut metot içerir.
- **Uymayan veya Zayıf Yer:** `backend/app/services/ai/llm_provider.py` içindeki `LLMProvider` arayüzü ISP açısından tartışmalıdır: hem `parse_expense` hem `suggest_category` metotlarını zorunlu kılar, ancak prototipteki `AIService` ve HTTP uç noktaları yalnızca `parse_expense` metodunu kullanır; dolayısıyla her `LLMProvider` gerçeklemesi ve sahte test sınıfı aktif kullanılmayan `suggest_category` metodunu da uygulamak zorundadır. Ayrıca `backend/app/repositories/transaction_repository.py` içindeki `TransactionRepository` 11 soyut metot (5 CRUD + 6 raporlama/analitik sorgusu) içerir; yalnızca `sum_monthly_expense` kullanan `BudgetService` veya yalnızca `list_category_expense_history` ve `update` kullanan `AnomalyObserver` bu geniş arayüzün tamamına bağımlıdır. Benzer şekilde `backend/app/repositories/category_repository.py` içindeki `CategoryRepository` hem `create`/`update`/`delete` hem de aynı işi yapan `save`/`delete_custom` soyut metotlarını birlikte taşır.

---

### 1.5 Bağımlılığın Tersine Çevrilmesi İlkesi (DIP — Dependency Inversion Principle)
- **Tanım:** Üst seviye iş mantığı modülleri alt seviye somut gerçeklemelere değil, her ikisi de ortak soyutlamalara bağlı olmalıdır.
- **Gerçek Kod Örneği:**
  - `backend/app/services/transaction_service.py` (`TransactionService.__init__`)
  - `backend/app/services/report_service.py` (`ReportService.__init__`)
  - `backend/app/services/ai/ai_service.py` (`AIService.__init__`)
  - `backend/app/api/dependencies.py` (`get_transaction_service`, `get_report_service`, `get_ai_service`)
- **Neden Uyuyor:** Servis sınıfları SQLAlchemy `Session` veya `google-genai` istemcisi gibi somut altyapı sınıflarını doğrudan oluşturmaz; `TransactionRepository`, `CategoryRepository`, `BudgetRepository`, `UserRepository`, `AIUsageLogRepository`, `LLMProvider`, `ForecastStrategy` ve `AnomalyStrategy` soyut `ABC` arayüzlerini kurucu enjeksiyonuyla alır. Somut sınıfların birbirine bağlanması yalnızca `dependencies.py` içinde toplanmıştır.
- **Uymayan veya Zayıf Yer:** `backend/app/services/ai/ai_service.py` dosyası somut `RuleBasedProvider` modülünden doğrudan `_normalize_tr` iç yardımcı fonksiyonunu içe aktarmaktadır (`from app.services.ai.rule_based_provider import _normalize_tr`). Ek olarak `backend/app/observers/budget_alert_observer.py` (`BudgetAlertObserver`) soyut bir arayüz yerine somut `BudgetService` sınıfına, `TransactionService` ise somut `DomainEventBus` ve `TransactionFactory` sınıflarına doğrudan bağlıdır. Ayrıca servis metotları (`AuthService`, `CategoryService`, `TransactionService`, `BudgetService`) API katmanının Pydantic şema sınıflarını (`RegisterRequest`, `TransactionCreateRequest`, `BudgetCreateRequest` vb.) doğrudan parametre olarak kabul eder.

---

## 2. Diğer Temel Yazılım Tasarım İlkeleri

### 2.1 DRY (Don't Repeat Yourself — Kendini Tekrar Etme)
- **Tanım:** Sistemdeki her iş kuralı veya ortak bilgi tek bir yetkili kaynakta tanımlanmalı, farklı dosyalara kopyalanarak çoğaltılmamalıdır.
- **Gerçek Kod Örneği:**
  - `backend/app/services/transaction_factory.py` (`TransactionFactory.tl_to_kurus`, `TransactionFactory.kurus_to_tl`)
  - `frontend/src/api/client.js` (`apiRequest`, `extractErrorMessage`)
- **Neden Uyuyor:** Parasal `Decimal` TL ↔ `int` kuruş dönüşümü tek noktada tanımlanmış; `TransactionService`, `BudgetService`, `ReportService`, `AIService`, `GeminiProvider`, `RuleBasedProvider` ve `AnomalyObserver` bu ortak metotları yeniden kullanır. Ön yüzde de Bearer JWT ekleme, `401` durumunda oturum temizleme ve Türkçe hata mesajı ayrıştırma tüm uç noktalar için tek `apiRequest` fonksiyonunda toplanmıştır.
- **Uymayan veya Zayıf Yer:**
  - `YYYY-MM` ay biçimi doğrulama regex'i (`_MONTH_PATTERN`) ve ayrıştırma mantığı hem `backend/app/services/budget_service.py` (`BudgetService._parse_year_month`) hem `backend/app/services/report_service.py` (`ReportService.parse_month`) içinde tekrarlanmaktadır.
  - `backend/app/repositories/transaction_repository.py` (`SqlAlchemyTransactionRepository`) içinde ay başı/sonu tarih aralığı hesabı (`calendar.monthrange` ile 3 satır) 4 ayrı metotta (`sum_monthly_expense`, `sum_by_category_for_month`, `sum_monthly_totals`, `list_anomalies_for_month`) birebir tekrar eder.
  - Ön yüzde `getCurrentMonth()` yardımcı fonksiyonu `frontend/src/pages/TransactionsPage.jsx`, `frontend/src/pages/BudgetPage.jsx` ve `frontend/src/pages/ReportsPage.jsx` dosyalarının üçünde de aynı biçimde kopyalanmıştır.

---

### 2.2 KISS (Keep It Simple, Stupid — Basit Tut)
- **Tanım:** Tasarım ve kod, gereksinimi karşılayacak en yalın ve anlaşılır yapıda tutulmalı, gereksiz karmaşıklıktan kaçınılmalıdır.
- **Gerçek Kod Örneği:**
  - `backend/app/observers/event_bus.py` (`DomainEventBus`)
  - `backend/app/services/analytics/forecast_strategy.py` (`MovingAverageForecastStrategy.forecast`)
  - `frontend/src/pages/ReportsPage.jsx` (saf CSS yatay çubuk grafik)
- **Neden Uyuyor:** Tek sunuculu SQLite prototipi için harici mesaj kuyruğu (RabbitMQ/Celery) kurmak yerine ~50 satırlık senkron ve hata-izole `DomainEventBus` tercih edilmiştir. Gelecek ay tahmini son 3 ayın tamsayı ortalamasıyla birkaç satırda çözülür; ön yüzde ağır bir grafik veya UI kütüphanesi eklenmeden saf CSS ile çubuk grafikler oluşturulmuştur.
- **Uymayan veya Zayıf Yer:** `backend/app/services/ai/gemini_provider.py` içindeki `GeminiProvider._call_gemini` metodunda her çağrı için yeni bir `ThreadPoolExecutor(max_workers=1)` açılıp hem `HttpOptions(timeout=...)` hem `future.result(timeout=...)` ile iki katmanlı zaman aşımı yönetilmekte ve her `except` kolunda `executor.shutdown(wait=False, ...)` tekrarlanmaktadır. Ayrıca `backend/app/repositories/category_repository.py` içinde `create`/`update`/`delete` metotlarının yanında aynı işi yapan `save`/`delete_custom` soyut metotlarının da bulunması arayüzü gereksiz yere büyütür.

---

### 2.3 YAGNI (You Aren't Gonna Need It — İhtiyacın Olmayacak Şeyi Yazma)
- **Tanım:** Güncel bir gereksinimi karşılamayan, yalnızca ileride gerekebileceği varsayımıyla eklenen özellik ve soyutlamalar kodlanmamalıdır.
- **Gerçek Kod Örneği:**
  - `backend/app/services/ai/llm_provider.py` (`LLMProvider`) ve `backend/app/main.py` (kayıtlı router listesi)
- **Neden Uyuyor:** Prototip kapsamı dışına alınan `FR-09` (tasarruf önerisi ve sohbet asistanı) için kod tabanına yarım bırakılmış `generate_savings_advice` metodu, sohbet router'ı veya kullanılmayan veritabanı tablosu eklenmemiştir; yalnızca çalışan dikey dilimin gerektirdiği uç noktalar (`auth`, `category`, `transaction`, `budget`, `ai`, `report`) geliştirilmiştir.
- **Uymayan veya Zayıf Yer:** `backend/app/services/report_service.py` içindeki `ReportService.__init__` kurucusu `anomaly_strategy: AnomalyStrategy` parametresini alıp `self._anomaly_strategy` alanında saklamakta, `backend/app/api/dependencies.py` (`get_report_service`) de bunu enjekte etmektedir; ancak `self._anomaly_strategy` sınıfın hiçbir metodunda kullanılmamaktadır (anomali tespiti kayıt sırasında `AnomalyObserver` tarafından yapılıp veritabanına yazılmaktadır). Benzer biçimde `LLMProvider.suggest_category` ve `GeminiProvider.suggest_category` mevcut HTTP API'sinde hiçbir uç noktadan çağrılmamaktadır.

---

### 2.4 Low Coupling (Düşük Bağımlılık)
- **Tanım:** Modüller birbirinin iç gerçekleme detaylarına mümkün olduğunca az bağımlı olmalı, böylece bir modüldeki değişiklik diğerlerinde zincirleme etki yaratmamalıdır.
- **Gerçek Kod Örneği:**
  - `backend/app/services/transaction_service.py` (`TransactionService._publish_transaction_event`) ile `backend/app/observers/event_bus.py` (`DomainEventBus`)
  - `backend/app/services/ai/gemini_provider.py` (`GeminiProvider`)
- **Neden Uyuyor:** `TransactionService` bütçe veya anomali sınıflarını hiç içe aktarmaz; yalnızca `TransactionCreatedEvent` yayınlar. `GeminiProvider` ise `RuleBasedProvider`'ı veya `AIUsageLogRepository`'yi bilmez; yalnızca kendi API çağrısını yapıp hata durumunda istisna fırlatır. Bu ayrım sayesinde modüller izole birim testlerle doğrulanabilmektedir.
- **Uymayan veya Zayıf Yer:** `backend/app/services/ai/ai_service.py` doğrudan `rule_based_provider` modülünün özel `_normalize_tr` fonksiyonuna ve sabit sağlayıcı adlarına (`"rule_based"`, `"gemini"`) bağlıdır. `TransactionService`, `BudgetService`, `CategoryService` ve `AuthService` doğrudan API katmanının Pydantic istek şemalarını (`*Request`) alır. Ayrıca `backend/app/repositories/transaction_repository.py` içindeki `SqlAlchemyTransactionRepository.list_recent_monthly_expense_totals` metodu SQLite'a özgü `func.strftime("%Y-%m", ...)` kullandığından veritabanı motoruna gizli bir bağımlılık taşır.

---

### 2.5 High Cohesion (Yüksek Uyum / İç Tutarlılık)
- **Tanım:** Bir sınıf veya modül içindeki tüm veri ve metotlar tek bir ortak amaca hizmet etmeli, birbiriyle yakından ilişkili olmalıdır.
- **Gerçek Kod Örneği:**
  - `backend/app/services/auth_service.py` (`AuthService`)
  - `backend/app/services/category_service.py` (`CategoryService`)
  - `backend/app/services/analytics/anomaly_strategy.py` (`ZScoreAnomalyStrategy`)
  - `backend/app/services/transaction_factory.py` (`TransactionFactory`)
- **Neden Uyuyor:** `AuthService` içindeki tüm metotlar (`register`, `login`, `get_user_by_id`, `update_preferences`) yalnızca kullanıcı kimliği ve hesap tercihleri etrafında toplanmıştır; `CategoryService` yalnızca kategori yaşam döngüsü ve sistem kategorisi korumasını yürütür; `ZScoreAnomalyStrategy` yalnızca Z-skoru istatistiğine odaklanır; `TransactionFactory` ise yalnızca geçerli `Transaction` üretimi ve tutar/tarih dönüşümlerini üstlenir.
- **Uymayan veya Zayıf Yer:** `backend/app/repositories/transaction_repository.py` içindeki `SqlAlchemyTransactionRepository` hem temel işlem CRUD metotlarını (`add`, `get_by_id`, `list_for_user`, `update`, `delete`) hem de bütçe, aylık özet, kategori dağılımı, tahmin ve anomali geçmişi için 6 farklı analitik toplama sorgusunu tek sınıfta birleştirir; bu da sınıfın iç odağını zayıflatır. Benzer biçimde `BudgetService` CRUD ile eşik değerlendirme mantığını aynı sınıfta tutmaktadır.

---

## 3. Özet Denetim Tablosu

| İlke | Güçlü Örnek (Dosya / Sınıf) | Başlıca Zayıf / Tartışmalı Nokta |
| :--- | :--- | :--- |
| **SRP** | `transaction_router.py` → `TransactionService` → `TransactionFactory` / Observer'lar | `AIService.parse_transaction` çok adımlı orkestrasyon; `BudgetService` CRUD + eşik hesabı |
| **OCP** | `DomainEventBus` + `TransactionObserver`, `ForecastStrategy`, `AnomalyStrategy` | `AIService`'te `"rule_based"` / `"gemini"` sabit kontrolleri; `AnomalyObserver`'da sabit `"(Z-skoru > 2)"` metni |
| **LSP** | `GeminiProvider` & `RuleBasedProvider` (`ParsedExpense`), `ForecastStrategy` | Hata fırlatma davranış farkı ve `AIService`'te `provider_name == "rule_based"` özel dallanması |
| **ISP** | `UserRepository`, `AIUsageLogRepository`, `ForecastStrategy`, `AnomalyStrategy` | `LLMProvider.suggest_category` kullanılmıyor; `TransactionRepository` 11 metotlu; `CategoryRepository`'de eş anlamlı metotlar |
| **DIP** | Servislerde `ABC` kurucu enjeksiyonu + `dependencies.py` | `AIService`'in `_normalize_tr` import'u; `BudgetAlertObserver` → `BudgetService`; servislerde Pydantic DTO kullanımı |
| **DRY** | `TransactionFactory.tl_to_kurus`/`kurus_to_tl`, `frontend/src/api/client.js` | `_MONTH_PATTERN` iki serviste, `monthrange` 4 repo metodunda, `getCurrentMonth()` 3 React sayfasında tekrar |
| **KISS** | `DomainEventBus`, `MovingAverageForecastStrategy`, saf CSS grafikler | `GeminiProvider._call_gemini` iki katmanlı timeout + `ThreadPoolExecutor`; `CategoryRepository` çift metotlar |
| **YAGNI** | `FR-09` sohbet/tasarruf kodunun prototipe eklenmemesi | `ReportService._anomaly_strategy` enjekte edilip hiç kullanılmıyor; `suggest_category` uç noktadan çağrılmıyor |
| **Low Coupling** | `TransactionService` ↔ `DomainEventBus` ↔ Observer'lar; `GeminiProvider` izolasyonu | `AIService` ↔ `rule_based_provider._normalize_tr`; SQLite'a özgü `func.strftime` |
| **High Cohesion** | `AuthService`, `CategoryService`, `ZScoreAnomalyStrategy`, `TransactionFactory` | `SqlAlchemyTransactionRepository` CRUD + 6 analitik sorguyu tek sınıfta topluyor |
