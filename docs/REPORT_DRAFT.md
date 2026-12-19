# Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi — Ders Raporu Taslağı

**Ders:** Yazılım Tasarımı  
**Proje:** Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi  
**Teknoloji Yığını:** Python 3.12, FastAPI, SQLAlchemy, SQLite, React (Vite), pytest, Gemini API (`google-genai`)

---

## 1. Giriş ve Amaç

Bireysel finans takibi yapan kullanıcılar için harcama kayıtlarını düzenli tutmak, kategori bazlı aylık sınırları aşmadan önce fark etmek ve geçmiş harcamalardan anlamlı öngörüler çıkarmak günlük hayatta sıkça aksayan süreçlerdir. Özellikle her harcamayı form alanlarına tek tek doldurmak kullanım sürtünmesi yaratır; diğer yandan yapay zeka tabanlı araçlara tüm finansal verileri kontrolsüzce aktarmak gizlilik (KVKK) ve dış servis bağımlılığı riskleri doğurur.

Bu projenin amacı; **katmanlı mimari**, **SOLID ilkeleri** ve **klasik tasarım desenleri (Repository, Strategy, Factory, Observer)** üzerine kurulu, bakım yapılabilir ve izole test edilebilir bir **Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi** tasarlamak ve çalışan bir prototip (dikey dilim) olarak gerçekleştirmektir.

Projenin temel tasarım hedefleri şunlardır:
1. **Veri İzolasyonu ve Güvenlik:** Çok kullanıcılı ortamda her kullanıcının finansal verisini kesin biçimde ayırmak ve parola/oturum güvenliğini standart mekanizmalarla sağlamak.
2. **Parasal Doğruluk:** Kayan noktalı (`float`) yuvarlama hatalarını tamamen ortadan kaldıran kuruş (`INTEGER`) + `Decimal` mimarisi kurmak.
3. **Dayanıklılık (Resilience):** Harici LLM servisi (Gemini API) yavaşladığında, kotası dolduğunda veya kullanıcı tarafından kapatıldığında temel bütçe ve harcama işlemlerinin kesintisiz çalışmasını garanti altına almak.
4. **Doğrulanabilir Mimari:** Gereksinimlerden (`SRS`) mimari kararlara (`ADR`), UML diyagramlarından gerçek koda ve otomatik `pytest` testlerine kadar uçtan uca izlenebilirlik sağlamak.

**İlgili Belgeler:** [README.md](../README.md), [SRS.md](SRS.md)

---

## 2. Gereksinimler (SRS Özeti)

Sistem gereksinimleri [SRS.md](SRS.md) belgesinde **10 fonksiyonel gereksinim (`FR-01`..`FR-10`)**, **9 fonksiyonel olmayan gereksinim (`NFR-01`..`NFR-09`)** ve **7 kullanım senaryosu (`UC-01`..`UC-07`)** olarak tanımlanmıştır.

### 2.1 Fonksiyonel Gereksinimler Özeti
- **`FR-01` Kullanıcı Kaydı ve Girişi:** E-posta ve parola ile kayıt, `bcrypt` tek yönlü özetleme, `60 dk` geçerli JWT erişim belirteci ve yetkisiz erişimde `401 Unauthorized`.
- **`FR-02` Gelir/Gider CRUD:** Pozitif tutar (`> 0`), tür (`INCOME`/`EXPENSE`), tarih, kategori ve açıklama alanlarıyla işlem ekleme, filtreli listeleme, güncelleme ve silme; kategori-işlem tür uyumu doğrulaması.
- **`FR-03` Kategori Yönetimi:** Sistem varsayılan kategorileri (`Market`, `Fatura`, `Ulaşım`, `Eğlence`, `Sağlık`, `Diğer`, `Maaş`) ile kullanıcıya özel kategoriler; sistem kategorileri silinemez/düzenlenemez (`403`), özel kategori silinince geçmiş işlemler veri kaybı olmadan `"Diğer / Kategorisiz"` (`category_id = NULL`) olarak korunur.
- **`FR-04` Aylık Bütçe Limiti ve Uyarı:** Genel veya gider kategorisi bazlı aylık limit; harcama `%80` eşiğini aştığında `WARNING`, `%100` eşiğini aştığında `EXCEEDED` uyarısı.
- **`FR-05` Doğal Dil ile Harcama Girişi:** Türkçe serbest metin (*"dün markette 250 TL harcadım"*) ayrıştırma, `Europe/Istanbul` saat diliminde göreli tarih çözümleme, **zorunlu düzenlenebilir önizleme** ve yalnızca kullanıcı onayından sonra veritabanına kayıt.
- **`FR-06` AI ile Otomatik Kategorilendirme:** Açıklamaya göre kullanıcının mevcut kategorileri arasından öneri üretme, dış servis kesintisinde kural tabanlı yedeğe düşme.
- **`FR-07` Aylık Harcama Tahmini:** Geçmiş aylık gider toplamlarından bir sonraki ay harcama tahmini.
- **`FR-08` Anormal Harcama Tespiti:** Kullanıcının aynı kategorideki geçmiş harcamalarından istatistiksel olarak belirgin biçimde sapan giderlerin işaretlenmesi ve gerekçelendirilmesi.
- **`FR-09` Tasarruf Önerisi ve Sohbet Asistanı:** Tasarım kapsamındadır; 10 günlük prototip süresi nedeniyle prototip kapsamı dışında bırakılmıştır.
- **`FR-10` Grafikli Raporlar:** Dönem filtresine bağlı aylık özet (gelir, gider, net) ve kategori bazlı dağılım grafiği + boş durum (`empty state`) mesajları.

### 2.2 Fonksiyonel Olmayan Gereksinimler Özeti
- **Güvenlik (`NFR-01`):** `bcrypt` parola hash, `60 dk` JWT, tüm sorgularda `user_id` sahiplik kontrolü.
- **Genişletilebilirlik (`NFR-02`) & Bakım (`NFR-03`):** AI sağlayıcısı, analiz algoritmaları ve veritabanı erişimi soyut arayüzler arkasında izole edilir.
- **Test Edilebilirlik (`NFR-04`):** Bellek içi SQLite ve sahte sağlayıcılarla canlı ağ/DB bağımlılığı olmadan `pytest` yürütümü.
- **Performans (`NFR-05`) & Dayanıklılık (`NFR-07`):** AI çağrılarında `<= 10 sn` zaman aşımı koruması ve kural tabanlı yedeğe zarif düşüş.
- **Kullanılabilirlik (`NFR-06`):** Tüm API hata mesajları Türkçe; doğal dil girişinde onay öncesi kayıt yapılmaz.
- **Gizlilik / KVKK (`NFR-08`) & Loglama (`NFR-09`):** `ai_enabled` ile AI kapatma, e-posta/telefon maskeleme ve `AI_USAGE_LOG` tablosunda çağrı/kota/hata kaydı.

**İlgili Belgeler:** [SRS.md](SRS.md), [01-usecase.md](diagrams/01-usecase.md)

---

## 3. Mimari ve Mimari Karar Kayıtları (ADR Özeti)

Sistem, tek sunucu / SQLite kısıtına uygun olarak **Katmanlı Mimari (`React UI → FastAPI Router → Service → Repository → SQLite`)** üzerine kurulmuştur. Sunum katmanı hiçbir veritabanı bağlantısı veya API anahtarı barındırmaz; tüm iletişim Bearer JWT taşıyan REST uç noktaları üzerinden yapılır.

[ARCHITECTURE.md](ARCHITECTURE.md) belgesinde kayıt altına alınan 7 temel Mimari Karar Kaydı (ADR) şunlardır:

| ADR ID | Mimari Karar | Temel Gerekçe |
| :--- | :--- | :--- |
| **ADR-01** | Katmanlı Mimari + Dependency Injection (`Depends`) | Route fonksiyonlarının SQL ve iş kurallarıyla şişmesini önler; FastAPI `Depends` ile testlerde bağımlılık değiştirmeyi kolaylaştırır. |
| **ADR-02** | Repository Deseni (`ABC` + `SqlAlchemy*`) | İş mantığını SQLAlchemy/SQLite detayından koparır; izole birim testleri ve ileride PostgreSQL'e geçişi kolaylaştırır. |
| **ADR-03** | Strategy Deseni (`LLMProvider`, `ForecastStrategy`, `AnomalyStrategy`) | Sağlayıcı veya algoritma değiştiğinde servis koduna dokunulmaz (`OCP`, `DIP`). |
| **ADR-04** | Senkron ve Hata-İzole Observer (`DomainEventBus`) | Harici mesaj kuyruğu karmaşıklığı olmadan bütçe ve anomali uyarılarını aynı HTTP yanıtında döndürür; observer hatası kaydı bozmaz. |
| **ADR-05** | Factory Deseni (`TransactionFactory`, `AIProviderFactory`) | Manuel/NLP işlem doğrulama ve kuruş dönüşümü ile AI sağlayıcı seçimini tek merkezde toplar. |
| **ADR-06** | Zaman Aşımı (`<= 10 sn`) + Kural Tabanlı Yedek + KVKK Kontrolü | `GeminiProvider` zaman aşımını uygular; `AIService` istisnayı yakalayıp `RuleBasedProvider`'a geçer ve her denemeyi `AI_USAGE_LOG`'a yazar. |
| **ADR-07** | JWT (`60 dk`) + `bcrypt` + Sahiplik İzolasyonu | React SPA ile durumsuz kimlik doğrulama ve her sorguda zorunlu `user_id` filtresi sağlar. |

**İlgili Belge:** [ARCHITECTURE.md](ARCHITECTURE.md)

---

## 4. UML Diyagramları ve Veri Modeli

Sistemin davranışsal, yapısal ve ilişkisel tasarımı `docs/diagrams/` altında dört ayrı Mermaid diyagram belgesiyle dokümante edilmiştir:

1. **Kullanım Senaryosu Diyagramı ([01-usecase.md](diagrams/01-usecase.md)):** Birincil aktör (Kayıtlı Kullanıcı) ile ikincil aktörler (Gemini API, Sistem Yöneticisi) arasındaki `UC-01`..`UC-07` ilişkilerini, `«extend»` (bütçe uyarısı, anomali işaretleme, otomatik kategorilendirme) ve `«include»` (loglama) bağlarını gösterir.
2. **Varlık-İlişki (ER) Diyagramı ([02-er.md](diagrams/02-er.md)):** `USER`, `CATEGORY`, `TRANSACTION`, `BUDGET` ve `AI_USAGE_LOG` tablolarını, benzersizlik kısıtlarını, `PRAGMA foreign_keys = ON` ile `ON DELETE SET NULL` kuralını ve parasal değerler için `INTEGER` kuruş seçiminin matematiksel gerekçesini belgelemektedir.
3. **Sınıf Diyagramları ([03-class.md](diagrams/03-class.md)):** Okunabilirlik için dört alt diyagrama bölünmüştür: (a) Servisler ve Repository'ler, (b) AI (`LLMProvider`, `Strategy`, `Factory`), (c) `Observer`, `DomainEventBus` ve olay akışı, (d) Alan modelleri.
4. **Sıra Diyagramları ([04-sequence.md](diagrams/04-sequence.md)):** İki kritik uçtan uca akışı adım adım gösterir:
   - Doğal dille harcama ekleme (`UC-03`): `ai_enabled` kontrolü → Gemini / timeout fallback → `AI_USAGE_LOG` → önizleme → kullanıcı onayı → `POST /api/transactions`.
   - Manuel gider ekleme ve bütçe aşımı uyarısı (`UC-02`, `FR-04`): tür doğrulaması → `TransactionFactory` → kayıt → `DomainEventBus` üzerinden senkron `BudgetAlertObserver` ve `AnomalyObserver` çalışması → `alerts` listesinin `201 Created` yanıtıyla dönmesi.

---

## 5. Tasarım Desenleri

Projede dört temel GoF tasarım deseni gerçek iş problemlerini çözmek amacıyla uygulanmıştır; yapay veya gereksiz desen eklenmemiştir:

- **Repository Deseni:** `UserRepository`, `CategoryRepository`, `TransactionRepository`, `BudgetRepository` ve `AIUsageLogRepository` soyut arayüzleri ile `SqlAlchemy*` gerçeklemeleri `backend/app/repositories/` altında bulunur. Her veri erişim sorgusunda `user_id` filtresi zorunludur.
- **Strategy Deseni:**
  - *AI Katmanı:* `LLMProvider` arayüzü, `GeminiProvider` ve `RuleBasedProvider` gerçeklemeleriyle değişebilir yapıdadır.
  - *Analitik Katmanı:* `ForecastStrategy` (`MovingAverageForecastStrategy`) ve `AnomalyStrategy` (`ZScoreAnomalyStrategy`) sınıfları `backend/app/services/analytics/` altında yer alır; `ReportService` ve `AnomalyObserver` somut algoritmaları bilmez.
- **Factory Deseni:**
  - `TransactionFactory` (`backend/app/services/transaction_factory.py`), TL (`Decimal`, en fazla 2 ondalık basamak) → kuruş (`int`) dönüşümünü, `amount_kurus > 0` kuralını ve `user.timezone` tarih çözümlemesini merkezileştirir.
  - `AIProviderFactory` (`backend/app/services/ai/ai_provider_factory.py`), `GEMINI_API_KEY` varsa `GeminiProvider`, yoksa doğrudan `RuleBasedProvider` üretir.
- **Observer Deseni:** `DomainEventBus`, `TransactionCreatedEvent`, `TransactionObserver`, `BudgetAlertObserver` ve `AnomalyObserver` sınıfları `backend/app/observers/` altındadır. `TransactionService` somut gözlemcileri bilmez; gözlemciler `backend/app/api/dependencies.py` içinde bus'a abone edilir.

Her desenin dosya yolu, sınıf adı, kanıt testi ve savunma soruları [PATTERNS_IN_CODE.md](PATTERNS_IN_CODE.md) belgesinde ayrıntılı biçimde yer almaktadır.

---

## 6. SOLID İlkeleri Denetimi

Kod tabanının SOLID ilkelerine uygunluğu aşağıdaki biçimde doğrulanmıştır:

- **Tek Sorumluluk İlkesi (SRP):** Router'lar yalnızca HTTP ve şema doğrulaması yapar; iş kuralları servislerde (`AuthService`, `CategoryService`, `TransactionService`, `BudgetService`, `AIService`, `ReportService`), nesne üretimi fabrikalarda, SQL sorguları repository'lerde ve işlem sonrası yan etkiler observer'larda izole edilmiştir.
- **Açık/Kapalı İlkesi (OCP):** Yeni bir tahmin algoritması, yeni bir anomali ölçütü, yeni bir LLM sağlayıcısı veya işlem sonrası yeni bir gözlemci (ör. e-posta bildirimi) eklendiğinde mevcut `ReportService`, `AIService` ve `TransactionService` sınıfları değiştirilmeden sistem genişletilebilir.
- **Liskov Yerine Geçme İlkesi (LSP):** `GeminiProvider` ve `RuleBasedProvider`, `LLMProvider` sözleşmesini aynı girdi/çıktı tipiyle (`ParsedExpense`) yerine getirir; `MovingAverageForecastStrategy` ve sahte stratejiler `ForecastStrategy` yerine sorunsuz geçer.
- **Arayüz Ayrımı İlkesi (ISP):** Depo arayüzleri tek bir şişkin genel arayüz yerine alan bazlı ayrılmıştır (`UserRepository`, `CategoryRepository`, `TransactionRepository`, `BudgetRepository`, `AIUsageLogRepository`). `LLMProvider` prototip kapsamında yalnızca aktif kullanılan iki metodu (`parse_expense`, `suggest_category`) içerir.
- **Bağımlılığın Tersine Çevrilmesi İlkesi (DIP):** Tüm servisler somut SQLAlchemy oturumlarına veya harici SDK istemcilerine değil, soyut `ABC` arayüzlerine constructor injection ile bağlıdır. Somut bağlantılar tek merkezde (`backend/app/api/dependencies.py`) kurulur.

Her ilkenin tek cümlelik tanımı, gerçek kod örnekleri ve dürüst zayıf noktaları (ör. `LLMProvider.suggest_category` ISP/YAGNI tartışması, `ReportService._anomaly_strategy` kullanılmayan bağımlılığı ve tekrar eden ay ayrıştırma yardımcıları) [PRINCIPLES_AUDIT.md](PRINCIPLES_AUDIT.md) belgesinde ayrıntılı biçimde belgelenmiştir.

**İlgili Belgeler:** [PRINCIPLES_AUDIT.md](PRINCIPLES_AUDIT.md), [PATTERNS_IN_CODE.md](PATTERNS_IN_CODE.md), [03-class.md](diagrams/03-class.md)

---

## 7. Uygulama ve Prototip Kapsamı

Uygulama, 10 günlük geliştirme süresi göz önünde bulundurularak [PROTOTYPE_SCOPE.md](PROTOTYPE_SCOPE.md) belgesinde tanımlanan dikey dilime sadık biçimde geliştirilmiştir:

- **Backend (`backend/app/`):**
  - Kimlik doğrulama (`/api/auth/register`, `/api/auth/login`, `/api/auth/me` GET/PATCH).
  - Kategori ve işlem CRUD (`/api/categories`, `/api/transactions` + tarih/kategori/tür filtreleri).
  - Bütçe yönetimi ve durum (`/api/budgets`, `/api/budgets/status?month=YYYY-MM`).
  - Doğal dil ayrıştırma önizlemesi (`/api/ai/parse-transaction`).
  - Raporlama ve analitik (`/api/reports/summary`, `/api/reports/category-breakdown`, `/api/reports/forecast`, `/api/reports/anomalies`).
  - CORS yalnızca `http://localhost:5173` için sınırlandırılmıştır (`allow_credentials=False`).
- **Frontend (`frontend/src/`):**
  - React + Vite + `react-router-dom`, ek UI veya grafik kütüphanesi kullanılmadan sade CSS ile geliştirilmiştir.
  - `src/api/client.js` üzerinden Bearer token ekleme, `401` durumunda otomatik çıkış (`sessionStorage` temizliği) ve backend `detail` alanından Türkçe hata gösterimi sağlanır.
  - **Sayfalar:** Giriş (`LoginPage`), Kayıt (`RegisterPage`), İşlemler (`TransactionsPage` — manuel form, doğal dil önizleme/onay kartı, uyarı rozetleri, kategori ekleme/silme), Bütçe (`BudgetPage` — renkli ilerleme çubukları ve limit CRUD), Raporlar (`ReportsPage` — özet kutuları, saf CSS yatay çubuk grafik, tahmin ve anormal gider listesi).
  - Üst menüde kullanıcı `AI Açık / AI Kapalı` anahtarıyla KVKK tercihini anında değiştirebilir.

**İlgili Belgeler:** [PROTOTYPE_SCOPE.md](PROTOTYPE_SCOPE.md), [README.md](../README.md)

---

## 8. Test Yaklaşımı ve Doğrulama

Kalite doğrulaması `pytest` üzerinde 17 birim testi + 26 entegrasyon/model testi = 43 test fonksiyonu ile gerçekleştirilmiştir. Bir test parametreli (iki girdi: 0 ve -500) olduğu için pytest toplam 44 senaryo çalıştırır (44 passed):

- **İzolasyon:** Her test, [conftest.py](../backend/tests/conftest.py) üzerinden sıfırdan oluşturulan bellek içi SQLite veritabanında çalışır; testler birbirini etkilemez ve gerçek Gemini API'ye çağrı yapılmaz.
- **Doğrulanan Kritik Kurallar:**
  - Parasal doğruluk (`Decimal` TL ↔ kuruş, `<= 0` ve 3 ondalık basamak `12.345` reddi, `CHECK` kısıtı).
  - Kullanıcılar arası veri izolasyonu (işlem, kategori, bütçe, rapor ve AI kategori eşlemesinde `404` / veri karışmaması).
  - `FR-03` sistem kategorisi koruması (`403`) ve özel kategori silinince işlemin `category_id = NULL` olarak korunması.
  - `Observer` hata izolasyonu ve `%80 WARNING` / `%100 EXCEEDED` / `ANOMALY` uyarı üretimi.
  - `AIService` timeout fallback (`TIMEOUT` + `FALLBACK` logları), `ai_enabled=false` (`403`), PII maskeleme ve onay öncesi veritabanına yazılmaması.
  - `Strategy` değiştirilebilirliği (`ReportService`'e sahte strateji enjeksiyonu).
- **Frontend Doğrulaması:** `npm run build` (Vite üretim derlemesi) ile sözdizimi ve paketleme doğrulaması yapılmıştır.

**İlgili Belge:** [TEST_REPORT.md](TEST_REPORT.md)

---

## 9. Riskler ve Sınırlılıklar

Projenin mevcut prototip aşamasındaki riskleri ve dürüst sınırlılıkları aşağıda özetlenmiştir:

1. **`FR-09` (Tasarruf Sohbet Asistanı) Prototip Dışıdır:** [PROTOTYPE_SCOPE.md](PROTOTYPE_SCOPE.md) uyarınca 10 günlük süre kısıtı nedeniyle `LLMProvider.generate_savings_advice` ve sohbet arayüzü uygulanmamıştır; yalnızca tasarım belgelerinde gelecek çalışma olarak konumlandırılmıştır.
2. **Gemini API Ücretsiz Katman ve Kota Sınırı (`R-01`):** Ücretsiz/öğrenci kotası dolduğunda veya ağ gecikmesi `10 sn` sınırını aştığında `AIService` otomatik olarak `RuleBasedProvider` yedeğine düşer. Kural tabanlı yedek yalnızca tanımlı regex ve Türkçe anahtar kelimelerle çalışır; çok karmaşık cümlelerde Gemini kadar esnek değildir.
3. **KVKK ve Gizlilik Notu (`NFR-08`, `R-04`):** E-posta ve telefon numaraları regex (`mask_pii`) ile maskelenmekte ve kullanıcı `ai_enabled=false` ile AI'yi tamamen kapatabilmektedir. Ancak serbest metin içinde kişinin adı, adresi veya IBAN gibi farklı kişisel veriler yazması durumunda regex tabanlı maskeleme bunları yakalamayabilir; üretim ortamında daha kapsamlı NER/PII süzgeci ve açık aydınlatma metni gerekir.
4. **SQLite Eşzamanlılık Kısıtı (`R-05`):** Tek dosya tabanlı SQLite yerel geliştirme ve bireysel kullanım için uygundur; yüksek eşzamanlı çok kullanıcılı üretim ortamında PostgreSQL'e geçiş önerilir (Repository soyutlaması bu geçiş maliyetini düşük tutar).
5. **Ön Yüz Otomatik Test Eksikliği:** Backend tarafında 17 birim testi + 26 entegrasyon/model testi = 43 test fonksiyonu (parametreli testle toplam 44 `pytest` senaryosu) bulunmasına karşın frontend tarafında yalnızca derleme doğrulaması (`npm run build`) yapılmıştır; bileşen/E2E testleri (Vitest/Playwright) henüz eklenmemiştir.

**İlgili Belgeler:** [SRS.md](SRS.md), [PROTOTYPE_SCOPE.md](PROTOTYPE_SCOPE.md)

---

## 10. Sonuç ve Gelecek Çalışma

Bu çalışmada; gereksinim analizinden (`SRS`) mimari karar kayıtlarına (`ADR`), UML diyagramlarından katmanlı Python/FastAPI backend ve React/Vite frontend kodlamasına kadar tutarlı bir yazılım mühendisliği süreci yürütülmüştür. Repository, Strategy, Factory ve Observer desenleri gerçek gereksinimleri (`NFR-01`..`NFR-09`, `FR-01`..`FR-10`) karşılamak için somut olarak uygulanmış ve 43 test fonksiyonuyla (parametreli senaryo dahil toplam 44 `pytest` senaryosu, 44 passed) doğrulanmıştır.

**Gelecek Çalışmalar:**
- `FR-09` Tasarruf Önerisi ve Sohbet Asistanı modülünün anonimleştirilmiş özet metrik bağlamıyla eklenmesi.
- `FR-06` manuel işlem formunda kategori boş bırakıldığında otomatik kategori önerisi uç noktasının arayüze bağlanması.
- `MovingAverageForecastStrategy` yanına mevsimsellik veya ağırlıklı ortalama tabanlı yeni `ForecastStrategy` gerçeklemelerinin eklenmesi.
- Veritabanının üretim ortamı için PostgreSQL'e ve Alembic migrasyon yönetimine taşınması.
- Frontend için Vitest bileşen testleri ve Playwright uçtan uca (E2E) testlerinin eklenmesi.

**İlgili Belgeler:** [ARCHITECTURE.md](ARCHITECTURE.md), [PATTERNS_IN_CODE.md](PATTERNS_IN_CODE.md), [TEST_REPORT.md](TEST_REPORT.md)
