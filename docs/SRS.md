# Yazılım Gereksinim Belirtimi (SRS)
**Proje:** Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi  
**Bağlam:** Yazılım Tasarımı Dersi — Gereksinim ve Tasarım Temeli  
**Teknoloji Yığını (Bağlam):** Python 3.12, FastAPI, SQLAlchemy, SQLite, React (Vite), pytest, Gemini API  

> **Başlangıç Varsayımları (Özet):**
> 1. Sistem, bireysel kullanıcıların kendi kişisel finans verilerini yöneteceği çok kullanıcılı bir web uygulamasıdır; her kullanıcının verisi diğerlerinden izole tutulur (kurumsal muhasebe içermez).
> 2. Varsayılan para birimi TL'dir; çoklu döviz kuru dönüştürme kapsam dışındadır.
> 3. Gerçek banka/kart API entegrasyonu (Open Banking) yapılmayacak; işlemler manuel veya doğal dil girişiyle eklenecektir.
> 4. Yapay zeka özellikleri harici LLM (Gemini API) üzerinden sağlanır; API kesintisinde temel CRUD işlemleri çalışmaya devam etmelidir.
> 5. Dağıtım, ders kapsamında yerel geliştirme / tek sunucu (SQLite) ortamı hedeflenerek tasarlanacaktır.

---

## 1. Giriş

### 1.1 Amaç
Bu belge, **Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi**'nin fonksiyonel ve fonksiyonel olmayan gereksinimlerini tanımlar; bu gereksinimlerin sonraki aşamalarda alınacak **mimari kararlara ve tasarım desenlerine (design patterns)** nasıl yön vereceğini gerekçelendirir.

### 1.2 Kapsam
Sistem; kullanıcıların gelir/gider işlemlerini kaydetmesini, kategori ve aylık bütçe limiti tanımlamasını, grafikli raporlar almasını ve doğal dilde harcama girişi, otomatik kategorilendirme, harcama tahmini, anomali tespiti ile tasarruf sohbet asistanı gibi yapay zeka destekli özellikleri kullanmasını kapsar. Çok kullanıcılı ortak bütçe, fatura ödeme, yatırım portföyü ve banka entegrasyonu kapsam dışındadır.

### 1.3 Tanımlar ve Kısaltmalar
| Terim / Kısaltma | Açıklama |
| :--- | :--- |
| **SRS** | Yazılım Gereksinim Belirtimi (Software Requirements Specification) |
| **FR / NFR** | Fonksiyonel Gereksinim / Fonksiyonel Olmayan Gereksinim |
| **UC** | Kullanım Senaryosu (Use Case) |
| **CRUD** | Oluşturma, Okuma, Güncelleme, Silme temel veri işlemleri |
| **NLP / LLM** | Doğal Dil İşleme / Büyük Dil Modeli (Gemini API) |
| **Anomali** | Kullanıcının geçmiş harcama örüntüsünden istatistiksel olarak sapan olağan dışı harcama |

---

## 2. Genel Tanım

### 2.1 Kullanıcı Türleri
* **Kayıtlı Standart Kullanıcı:** Sisteme kimlik doğrulaması ile giriş yapan, kendi gelir/giderlerini, kategorilerini ve bütçe limitlerini yöneten, AI asistanı ve raporları kullanan temel aktör.
* **Sistem Yöneticisi / Geliştirici (İkincil):** Uygulama sağlığını, API kota kullanımını ve hata kayıtlarını izleyen teknik rol (ayrı bir yönetim paneli gerektirmez, log/konfigürasyon düzeyindedir).

### 2.2 Varsayımlar
* Kullanıcılar güncel bir web tarayıcısı ve internet erişimi (AI özellikleri için) üzerinden sisteme bağlanır.
* Tarih belirtilmeyen doğal dil girdilerinde (ör. "markette 250 TL harcadım") ve "dün", "geçen hafta" gibi göreceli ifadelerde tarih çözümlemesi kullanıcının saat diliminde (`Europe/Istanbul`) yapılır.
* AI çıktıları (kategori tahmini, tasarruf önerisi) kesin finansal tavsiye değil, kullanıcı onayına/düzenlemesine açık yardımcı önerilerdir.

### 2.3 Kısıtlar
* **Veritabanı Kısıtı:** Tek dosya tabanlı SQLite kullanılacağı için yüksek eşzamanlı yazma (high concurrency) senaryoları yerine tekil kullanıcı oturumları hedeflenir.
* **Dış Servis Kısıtı:** Gemini API ücretsiz/öğrenci kotası (dakikalık/günlük istek ve token limiti) nedeniyle gereksiz AI çağrılarından kaçınılmalıdır.
* **Güvenlik Kısıtı:** Kullanıcı şifreleri düz metin saklanamaz; API anahtarları istemci tarafına (React) asla gönderilemez.

---

## 3. Fonksiyonel Gereksinimler

| ID | Gereksinim Açıklaması | Öncelik | İlgili UC | Aday Tasarım | Kabul Kriteri |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-01** | **Kullanıcı Kaydı ve Girişi:** Kullanıcı e-posta ve parola ile kayıt olabilmeli, JWT/oturum belirteci alarak giriş ve çıkış yapabilmelidir. | Yüksek | UC-01 | Repository + Dependency Injection | Geçerli bilgilerle kayıt sonrası şifre hash'lenerek saklanır; girişte geçerli token döner; yetkisiz istekler `401` alır. |
| **FR-02** | **Gelir/Gider CRUD:** Kullanıcı tutar, tür (gelir/gider), tarih, kategori ve açıklama alanlarıyla işlem ekleyebilmeli, listeleyebilmeli, güncelleyebilmeli ve silebilmelidir. | Yüksek | UC-02 | Repository + Factory | Negatif/sıfır tutar engellenir; kullanıcı yalnızca kendi işlemlerini görüntüleyip düzenleyebilir. |
| **FR-03** | **Kategori Yönetimi:** Sistem varsayılan kategoriler (Market, Fatura, Ulaşım vb.) sunmalı; kullanıcı özel kategori oluşturup silebilmelidir. | Yüksek | UC-04 | Repository | Kategori silindiğinde ilişkili eski işlemler veri bütünlüğünü bozmaz ("Diğer/Kategorisiz" olarak korunur). |
| **FR-04** | **Aylık Bütçe Limiti ve Uyarı:** Kullanıcı genel veya kategori bazlı aylık harcama limiti belirleyebilmeli; %80 ve %100 eşiklerinde görsel uyarı almalıdır. | Yüksek | UC-04 | Observer | Yeni gider eklendiğinde ilgili ayın toplam harcaması limiti aşıyorsa yanıt/arayüzde uyarı bayrağı gösterilir. |
| **FR-05** | **Doğal Dil ile Harcama Girişi:** Kullanıcı *"dün markette 250 TL harcadım"* gibi serbest metin girdiğinde sistem tutar, tarih, kategori ve açıklamayı ayrıştırıp önizleme sunmalıdır. | Yüksek | UC-03 | Strategy + Factory | Metinden geçerli JSON alanları çıkarılır; tutar çıkarılamazsa önizleme oluşmaz ve kullanıcıdan düzeltme istenir. Onay olmadan veritabanına kayıt yazılmaz. |
| **FR-06** | **AI ile Otomatik Kategorilendirme:** Manuel işlem girişinde açıklama girildiğinde veya kategori boş bırakıldığında sistem uygun kategoriyi otomatik önermelidir. | Orta | UC-02 | Strategy + Zaman Aşımı / Yedek | Mevcut kullanıcı kategorileri arasından en uygun eşleşme döndürülür; API yanıt veremezse kural tabanlı veya varsayılan kategori atanır. |
| **FR-07** | **Aylık Harcama Tahmini:** Geçmiş aylardaki harcama verilerine dayanarak kullanıcının ay sonu tahmini harcaması hesaplanmalıdır. | Orta | UC-05 | Strategy | En az 1 aylık (veya yeterli gün sayısı) veri varsa dönem sonu tahmini ve günlük ortalama harcama gösterilir. |
| **FR-08** | **Anormal Harcama Tespiti:** Kullanıcının geçmiş ortalamasının belirgin şekilde (ör. standart sapma/eşik çarpanı) üzerinde olan harcamalar anormal olarak işaretlenmelidir. | Orta | UC-05 | Strategy + Observer | Eşik üstü harcamalar işlem listesinde ve özet panelde "Anormal" etiketiyle vurgulanır ve gerekçesi belirtilir. |
| **FR-09** | **Tasarruf Önerisi ve Sohbet Asistanı:** Kullanıcı bütçe durumunu sorabileceği ("Bu ay nerede kısabilirim?") bir sohbet arayüzü üzerinden kişiselleştirilmiş öneri alabilmelidir. | Orta | UC-06 | Strategy + Factory | Asistan yalnızca kullanıcının özet finansal verilerini bağlam olarak kullanır; halüsinasyonu azaltmak için gerçek toplamları referans verir. |
| **FR-10** | **Grafikli Raporlar:** Sistem seçilen tarih aralığı için kategori dağılımı (pasta/halka) ve aylık gelir-gider trendi (çubuk/çizgi) grafikleri üretmelidir. | Yüksek | UC-07 | Repository | Filtre değiştiğinde grafik verileri 1 saniye içinde güncellenir; veri yoksa boş durum (empty state) mesajı gösterilir. |

---

## 4. Fonksiyonel Olmayan Gereksinimler

| ID | Kategori | Gereksinim Tanımı ve Ölçütü |
| :--- | :--- | :--- |
| **NFR-01** | **Güvenlik** | Parolalar güçlü tek yönlü hash (ör. bcrypt/argon2) ile saklanmalı; JWT oturum belirteci geçerlilik süresi `60 dk` ile sınırlandırılmalı ve korumalı uç noktalar kullanıcı sahipliği (ownership) doğrulaması yapmalıdır. |
| **NFR-02** | **Genişletilebilirlik** | Yapay zeka servisi (Gemini) ve veri erişim katmanı, uygulama iş mantığına doğrudan gömülmemeli; ileride başka bir LLM sağlayıcısı veya veritabanı ile değiştirilebilmelidir. |
| **NFR-03** | **Bakım Yapılabilirlik** | Backend; yönlendirme (API), iş mantığı (Service), veri erişimi (Repository) ve dış servis (AI Client) sorumluluklarını net ayıran modüler bir yapıda olmalıdır. |
| **NFR-04** | **Test Edilebilirlik** | İş mantığı birimleri, gerçek veritabanına veya canlı Gemini API'ye bağlanmadan sahte/taklit (mock/fake) nesnelerle `pytest` üzerinden izole test edilebilmelidir. |
| **NFR-05** | **Performans** | Standart CRUD ve rapor sorguları yerel ortamda ortalama `< 300 ms`, AI gerektiren istekler ise zaman aşımı koruması (`<= 10 sn`) ile yanıt vermelidir. |
| **NFR-06** | **Kullanılabilirlik** | Doğal dil girişi ve AI önerileri, kullanıcıya son onay/düzenleme imkanı vermeli; hata durumlarında teknik stack trace yerine anlaşılır Türkçe mesajlar gösterilmelidir. |
| **NFR-07** | **Dayanıklılık (Resilience)** | Harici AI servisi erişilemez olduğunda sistem çökmek yerine zarif düşüş (graceful degradation) uygulayarak temel bütçe/CRUD işlevlerini sürdürmelidir. |
| **NFR-08** | **Gizlilik (KVKK)** | Yapay zeka servisine gönderilen veri kapsamı (yalnızca işlem tutarı, kategori ve özet metin) kullanıcıya açıkça bildirilmeli ve kullanıcı ayarlarından AI özellikleri kapatılabilmelidir. |
| **NFR-09** | **Loglama** | Sistem yöneticisi rolü için uygulama hataları, dış servis zaman aşımları ve Gemini API kota/kullanım kayıtları yapılandırılmış log dosyalarında tutulmalıdır. |

---

## 5. Kullanım Senaryoları Listesi

| ID | Kullanım Senaryosu | Aktör | Amaç |
| :--- | :--- | :--- | :--- |
| **UC-01** | Kayıt Olma ve Oturum Açma | Kullanıcı | Kişisel finans verilerine güvenli erişim sağlamak. |
| **UC-02** | Manuel Gelir/Gider Ekleme & Düzenleme | Kullanıcı | Bütçe hareketlerini standart form üzerinden kaydetmek ve güncellemek. |
| **UC-03** | Doğal Dille Hızlı Harcama Ekleme | Kullanıcı | Tek cümle yazarak tarih, tutar ve kategoriyi otomatik doldurmak. |
| **UC-04** | Kategori ve Aylık Limit Tanımlama | Kullanıcı | Harcama sınırları koyarak aşım riskini önceden görmek. |
| **UC-05** | Aylık Tahmin ve Anomali İnceleme | Kullanıcı | Ay sonu harcama projeksiyonunu ve olağan dışı harcamaları fark etmek. |
| **UC-06** | AI Asistan ile Tasarruf Analizi | Kullanıcı | Mevcut harcama verilerine dayalı somut tasarruf önerileri almak. |
| **UC-07** | Grafikli Dönem Raporu Görüntüleme | Kullanıcı | Gelir/gider dengesini ve kategori paylarını görsel olarak analiz etmek. |

> **Dış Sistem (İkincil Aktör) Notu:** **Gemini API**, `UC-03` (doğal dil ayrıştırma) ve `UC-06` (tasarruf sohbet asistanı) başta olmak üzere yapay zeka destekli analiz akışlarında sistemin dışarıdan tükettiği **ikincil aktör** (harici sistem) olarak konumlanır.

---

## 6. Tasarıma Etki (Design Impact) Tablosu

Bu bölüm, mimari ve detaylı tasarım aşamalarında değerlendirilecek **aday** kararları ve kodda uygulanacak temel tasarım desenlerini (**Repository, Strategy, Observer, Factory**) özetler (kesin kararlar Tasarım Dokümanında verilecektir):

| İlgili NFR / Gereksinim | Mimari / Tasarım Sorunu | Aday Mimari Karar / Tasarım Deseni | SOLID İlkesi | Gerekçe |
| :--- | :--- | :--- | :--- | :--- |
| **NFR-02** (Genişletilebilirlik) | AI sağlayıcısı (Gemini) veya tahmin/anomali algoritmaları ileride değişebilir. | **Strategy Deseni** (`LLMProvider`, `ForecastStrategy`, `AnomalyStrategy`) | **OCP, DIP** | İş mantığı soyut arayüze bağlı kalır; yeni sağlayıcı veya algoritma mevcut kodu bozmadan eklenir. |
| **FR-02, FR-05, FR-09** (Nesne Üretimi) | Gelir/gider işlem türlerinin veya konfigürasyona göre uygun AI sağlayıcısının oluşturulması. | **Factory Deseni** (`TransactionFactory`, `AIProviderFactory`) | **SRP, OCP** | Nesne oluşturma ve doğrulama mantığı istemci koddan ayrılır; yeni tür veya sağlayıcı eklemek tek noktadan yönetilir. |
| **NFR-03, NFR-04** (Bakım & Test) | FastAPI route'larının SQL sorgularıyla şişmesi ve `pytest` sırasında canlı DB/API bağımlılığı. | **Katmanlı Mimari** + **Repository Deseni** (`TransactionRepository`) + **DI** | **SRP, DIP** | Veri erişimi soyutlanır; birim testler bellek içi DB veya sahte depolarla izole ve hızlı çalışır. |
| **FR-04, FR-08** (Bütçe & Anomali Yan Etkileri) | Harcama eklendiğinde bütçe eşiği kontrolü ve anomali işaretleme gibi yan etkilerin artması. | **Observer Deseni** (işlem sonrası olay dinleyicileri) | **SRP, OCP** | Yeni bir harcama eklendiğinde bütçe uyarısı ve anomali denetimi gevşek bağlı (decoupled) tetiklenir. |
| **NFR-07** (Dayanıklılık) & **FR-05/06** | Gemini API yavaşladığında veya kota dolduğunda uygulamanın kilitlenmesi. | **Basit Zaman Aşımı + Kural Tabanlı Yedek** (Timeout + Fallback) | **DIP, ISP** | AI yanıt vermezse veya süre dolarsa temel CRUD devam eder; basit anahtar kelime eşleşmesi devreye girer. |

> **Adapter ve Strategy Farkı:** Bu tasarımda **Strategy**, aynı işi yapan farklı davranışları (ör. Gemini vs. kural tabanlı yedek veya farklı anomali algoritmaları) çalışma zamanında değiştirebilmek için kullanılırken; **Adapter** yalnızca uyumsuz bir dış kütüphane/SDK arayüzünü kendi tanımladığımız `LLMProvider` arayüzüne çevirmek gerektiğinde yardımcı sarmalayıcı olarak kullanılır.

---

## 7. Riskler ve Tasarımda Azaltma Stratejileri

| Risk | Olasılık / Etki | Tasarımda Azaltma (Mitigation) Stratejisi |
| :--- | :--- | :--- |
| **R-01: Gemini API Kotası / Erişim Kesintisi** | Yüksek / Yüksek | 1) Tüm AI çağrıları tek bir `AIService` / `LLMProvider` soyutlaması arkasında toplanır; zaman aşımı (`timeout`) ve yeniden deneme (`retry`) sınırlandırılır.<br>2) Otomatik kategorilendirme için sık tekrar eden açıklamalarda **önbellek (cache)** veya basit **kural tabanlı fallback** (ör. "migros" → Market) kullanılır.<br>3) AI hatası ana işlem kaydını (CRUD) asla bloklamaz. |
| **R-02: LLM Halüsinasyonu ve Hatalı JSON Çıktısı** | Orta / Yüksek | 1) Gemini'den yapılandırılmış çıktı (Structured Output / JSON Schema) istenir ve yanıt **Pydantic** şeması ile doğrulanır.<br>2) Doğal dil girişinde (FR-05) veritabanına doğrudan yazma yapılmaz; **kullanıcı onay adımı** zorunlu tutulur.<br>3) Sohbet asistanına ham yetki verilmez; yalnızca salt-okunur özet metrikler prompt bağlamına enjekte edilir. |
| **R-03: Maliyet / Token Tüketimi Artışı** | Orta / Orta | Sohbet geçmişi ve işlem listesi prompt'a ham olarak değil, **aylık/kategorik özetlenmiş (aggregated)** biçimde gönderilir. |
| **R-04: Veri Gizliliği ve Prompt Güvenliği** | Düşük / Yüksek | Kullanıcı parolaları ve kimlik bilgileri LLM prompt'larına asla dahil edilmez; yalnızca anonimleştirilmiş tutar/kategori/tarih özetleri paylaşılır. |
| **R-05: SQLite Eşzamanlılık Kısıtı** | Düşük / Orta | SQLAlchemy oturum yönetimi istek bazlı kısa ömürlü tutulur; Repository soyutlaması sayesinde ihtiyaç halinde PostgreSQL'e geçiş maliyeti düşük tutulur. |
