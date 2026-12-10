# Prototip Kapsamı (Prototype Scope)

**Proje:** Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi  
**Referans Belgeler:** [SRS.md](SRS.md), [ARCHITECTURE.md](ARCHITECTURE.md)

---

## 1. Gerekçe

Projenin toplam geliştirme süresi **10 gün** ile sınırlıdır. [SRS.md](SRS.md), [ARCHITECTURE.md](ARCHITECTURE.md) ve diyagram belgeleri sistem tasarımının tamamını kapsarken, geliştirilecek prototip bu mimarinin ve temel tasarım desenlerinin uçtan uca uygulanabilirliğini kanıtlayan çalışan bir dikey dilim (vertical slice) olarak kapsamlandırılmıştır.

---

## 2. Fonksiyonel Gereksinim Kapsam Tablosu (`FR-01`..`FR-10`)

| FR ID | Gereksinim | Durum | Kısa Not |
| :--- | :--- | :--- | :--- |
| **FR-01** | Kullanıcı Kaydı ve Girişi | **Tam** | E-posta/parola hash'leme, `60 dk` JWT oturumu ve `401` erişim kontrolü eksiksiz uygulanır. |
| **FR-02** | Gelir/Gider CRUD | **Tam** | Kuruş (`INTEGER`) tabanlı pozitif tutar kontrolü, tür uyumu ve sahiplik izolasyonu ile tam uygulanır. |
| **FR-03** | Kategori Yönetimi | **Tam** | Sistem varsayılanları + özel kategori oluşturma/silme ve `ON DELETE SET NULL` ("Diğer/Kategorisiz") kuralı tam uygulanır. |
| **FR-04** | Aylık Bütçe Limiti ve Uyarı | **Tam** | Genel/kategori bazlı aylık limit tanımlama ve `%80` / `%100` eşik uyarıları `Observer` ile tam uygulanır. |
| **FR-05** | Doğal Dil ile Harcama Girişi | **Tam** | `Europe/Istanbul` tarih çözümlemesi, zorunlu önizleme/onay adımı ve zaman aşımında yedek geçişi tam uygulanır. |
| **FR-06** | AI ile Otomatik Kategorilendirme | **Tam** | Kategori boş bırakıldığında `GeminiProvider` önerisi, hata/zaman aşımında `RuleBasedProvider` yedeği tam uygulanır. |
| **FR-07** | Aylık Harcama Tahmini | **Sadeleştirilmiş** | Yalnızca tek strateji (`MovingAverageForecastStrategy`) ile günlük ortalama ve ay sonu projeksiyonu hesaplanır. |
| **FR-08** | Anormal Harcama Tespiti | **Sadeleştirilmiş** | Yalnızca `ZScoreAnomalyStrategy` ile eşik üstü harcamalar işaretlenir ve gerekçesi gösterilir. |
| **FR-09** | Tasarruf Önerisi ve Sohbet Asistanı | **Prototip dışı** | Tasarımda `LLMProvider.generate_savings_advice` arayüzünde yer alır; 10 günlük süre nedeniyle gelecek çalışma olarak bırakılmıştır. |
| **FR-10** | Grafikli Raporlar | **Sadeleştirilmiş** | Dönem filtresine bağlı kategori dağılımı grafiği (pasta/halka) ve boş durum (`empty state`) mesajı uygulanır. |

---

## 3. Fonksiyonel Olmayan Gereksinimler (`NFR-01`..`NFR-09`)

Tüm fonksiyonel olmayan gereksinimler (`NFR-01`..`NFR-09`) prototipte geçerlidir. `NFR-09` (Loglama) kapsamı, harici bir izleme paneli yerine `AI_USAGE_LOG` veritabanı tablosu ve `core/logging.py` üzerinden üretilen yapılandırılmış log dosyası ile sınırlı tutulmuştur.

---

## 4. Demoda Gösterilecek Tasarım Kararları

- **Katmanlı Mimari:** İsteklerin `React UI → FastAPI Router → Service → Repository → SQLite` akışıyla sorumlulukları ayrılmış biçimde işlenmesi.
- **Repository Deseni:** Servislerin soyut depo arayüzlerine bağımlı kalması ve canlı veritabanı olmadan izole `pytest` birim testlerinin çalıştırılması.
- **Strategy Deseni (`GeminiProvider` / `RuleBasedProvider`):** `GeminiProvider` zaman aşımına veya hataya düştüğünde `AIService`'in istisnayı yakalayıp kural tabanlı yedeğe kesintisiz geçmesi.
- **Factory Deseni:** `TransactionFactory` ile manuel/NLP işlem üretiminin ve `AIProviderFactory` ile ana/yedek sağlayıcı oluşturmanın tek merkezden yönetilmesi.
- **Observer Deseni (Bütçe Uyarısı):** Gider kaydı sonrası `DomainEventBus` üzerinden `BudgetAlertObserver`'ın senkron çalışarak `%80`/`%100` uyarısını `event.alerts` ile yanıta eklemesi.
- **Kullanıcı Onaylı Kayıt (`FR-05`):** Doğal dil girişinin önce önizleme olarak sunulması ve kullanıcı onaylamadan veritabanına yazılmaması.
- **AI Kapatma / KVKK (`NFR-08`):** Kullanıcı ayarlarından `ai_enabled = false` yapıldığında `GeminiProvider`'ın hiç çağrılmaması ve kullanıcının manuel forma yönlendirilmesi.
