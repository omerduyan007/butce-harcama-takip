# Kullanım Senaryosu (Use Case) Diyagramı ve Senaryo Tablosu

**Proje:** Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi  
**Referans Belge:** [SRS.md](../SRS.md)  
**Karşılanan Gereksinimler:**
- **Fonksiyonel Gereksinimler:** `FR-01`, `FR-02`, `FR-03`, `FR-04`, `FR-05`, `FR-06`, `FR-07`, `FR-08`, `FR-09`, `FR-10`
- **Fonksiyonel Olmayan Gereksinimler:** `NFR-01`, `NFR-05`, `NFR-06`, `NFR-07`, `NFR-08`, `NFR-09`

---

## 1. Kullanım Senaryosu Diyagramı (Flowchart Yaklaşımı)

Mermaid'de yerel UML Use Case diyagramı bulunmadığı için aktörler, sistem sınırı, kullanım senaryoları (`UC-01`..`UC-07`) ve `«include»` / `«extend»` ilişkileri `flowchart LR` ile modellenmiştir.

```mermaid
flowchart LR
    User(["Kullanıcı (Kayıtlı Standart Kullanıcı)"])
    Admin(["Sistem Yöneticisi / Geliştirici"])
    Gemini(["Gemini API (Harici LLM)"])

    subgraph System["Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi"]
        UC01(("UC-01: Kayıt Olma ve Oturum Açma"))
        UC02(("UC-02: Manuel Gelir/Gider Ekleme & Düzenleme"))
        UC03(("UC-03: Doğal Dille Hızlı Harcama Ekleme"))
        UC04(("UC-04: Kategori ve Aylık Limit Tanımlama"))
        UC05(("UC-05: Aylık Tahmin ve Anomali İnceleme"))
        UC06(("UC-06: AI Asistan ile Tasarruf Analizi"))
        UC07(("UC-07: Grafikli Dönem Raporu Görüntüleme"))

        AuthCheck(["JWT Oturum & Sahiplik Doğrulama"])
        AutoCat(["Otomatik Kategorilendirme (FR-06)"])
        BudgetAlert(["Bütçe Eşik Uyarısı %80 / %100 (FR-04)"])
        AnomalyFlag(["Anormal Harcama İşaretleme (FR-08)"])
        AuditLog(["Hata & API Kota Loglama (NFR-09)"])
    end

    %% Birincil aktör bağlantıları
    User --> UC01
    User --> UC02
    User --> UC03
    User --> UC04
    User --> UC05
    User --> UC06
    User --> UC07

    %% İkincil aktör: Sistem Yöneticisi
    Admin --> AuditLog

    %% Ortak include: Kimlik doğrulama
    UC02 -.->|"«include»"| AuthCheck
    UC03 -.->|"«include»"| AuthCheck
    UC04 -.->|"«include»"| AuthCheck
    UC05 -.->|"«include»"| AuthCheck
    UC06 -.->|"«include»"| AuthCheck
    UC07 -.->|"«include»"| AuthCheck

    %% AI ve yan etki include/extend ilişkileri
    UC02 -.->|"«extend» kategori boşsa"| AutoCat
    AutoCat -.->|"«include» öneri al"| Gemini

    UC03 -.->|"«include» ayrıştır"| Gemini
    UC06 -.->|"«include» özet bağlamla öneri"| Gemini

    UC02 -.->|"«extend» gider kaydında"| BudgetAlert
    UC03 -.->|"«extend» onaylı gider kaydında"| BudgetAlert
    UC02 -.->|"«extend» eşik üstü giderde"| AnomalyFlag
    UC03 -.->|"«extend» eşik üstü giderde"| AnomalyFlag

    %% Loglama ilişkisi
    UC03 -.->|"«include» kota/süre kaydet"| AuditLog
    AutoCat -.->|"«include» kota/süre kaydet"| AuditLog
    UC06 -.->|"«include» kota/süre kaydet"| AuditLog
```

---

## 2. Kullanım Senaryoları Özet Tablosu (`UC-01`..`UC-07`)

| UC ID & Adı | İlgili FR / NFR | Ön Koşul | Ana Akış (3-5 Adım) | Alternatif / Hata Akışı |
| :--- | :--- | :--- | :--- | :--- |
| **UC-01: Kayıt Olma ve Oturum Açma** | `FR-01`, `NFR-01`, `NFR-06` | Kullanıcı uygulamaya erişmiş ve aktif bir oturuma sahip değildir. | 1. Kullanıcı e-posta ve parolasını kayıt veya giriş formuna girer.<br>2. Sistem giriş bilgilerini doğrular; kayıtta parolayı tek yönlü hash (`bcrypt`/`argon2`) ile saklar.<br>3. Sistem `60 dk` geçerli JWT belirtecini üretip istemciye döner.<br>4. Kullanıcı yetkilendirilmiş ana panele yönlendirilir. | • Hatalı e-posta/parola veya süresi dolmuş/geçersiz token durumunda sistem `401 Unauthorized` ve anlaşılır Türkçe hata mesajı döner.<br>• Kayıtta e-posta zaten kayıtlıysa işlem reddedilir (`409 Conflict`). |
| **UC-02: Manuel Gelir/Gider Ekleme & Düzenleme** | `FR-02`, `FR-04`, `FR-06`, `FR-08`, `NFR-01`, `NFR-05`, `NFR-07` | Kullanıcı geçerli JWT ile oturum açmıştır. | 1. Kullanıcı tutar, tür (`INCOME`/`EXPENSE`), tarih, açıklama ve (isteğe bağlı) kategori seçerek formu gönderir.<br>2. Kategori boş bırakıldıysa sistem (`ai_enabled = true` ise) Gemini API ile otomatik kategori önerir.<br>3. Sistem tutarın pozitif olduğunu ve sahiplik kuralını doğrulayıp işlemi SQLite'a kaydeder.<br>4. `Observer` dinleyicileri bütçe eşiklerini (`%80`/`%100`) ve anomali durumunu değerlendirip yanıtla birlikte uyarı bayraklarını döner. | • Tutar `<= 0` ise doğrulama hatası (`422`) döner ve kayıt engellenir.<br>• Gemini API `<= 10 sn` içinde yanıt vermezse veya hata verirse kural tabanlı yedek (`RuleBasedFallbackProvider`) veya varsayılan kategori atanır; CRUD kaydı kesintiye uğramaz (`NFR-07`). |
| **UC-03: Doğal Dille Hızlı Harcama Ekleme** | `FR-05`, `FR-04`, `FR-08`, `NFR-05`, `NFR-06`, `NFR-07`, `NFR-08`, `NFR-09` | Kullanıcı oturum açmıştır ve kullanıcı ayarlarında AI özellikleri etkindir (`ai_enabled = true`). | 1. Kullanıcı serbest metin girer (ör. *"dün markette 250 TL harcadım"*).<br>2. Sistem `Europe/Istanbul` saat dilimini referans alarak metni `Gemini API`'ye gönderir ve dönen yapılandırılmış JSON çıktısını Pydantic ile doğrular.<br>3. Sistem ayrıştırılan tutar, tarih, kategori ve açıklamayı **önizleme** olarak kullanıcıya sunar.<br>4. Kullanıcı alanları kontrol eder/düzenler ve onaylar; sistem işlemi kaydeder ve `Observer` uyarılarını (`FR-04`, `FR-08`) tetikler. | • Metinden tutar çıkarılamazsa önizleme oluşturulmaz, veritabanına yazılmaz ve kullanıcıdan metni düzeltmesi istenir.<br>• `Gemini API` zaman aşımına uğrarsa (`> 10 sn`), kota dolarsa veya `ai_enabled = false` ise kullanıcıya anlaşılır Türkçe bilgi verilir ve manuel giriş formuna (`UC-02`) yönlendirilir. |
| **UC-04: Kategori ve Aylık Limit Tanımlama** | `FR-03`, `FR-04`, `NFR-01`, `NFR-05` | Kullanıcı oturum açmıştır. | 1. Kullanıcı varsayılan ve özel kategorilerini görüntüler; yeni özel kategori ekler veya mevcut bir özel kategoriyi siler.<br>2. Kullanıcı genel veya kategori bazlı aylık bütçe limiti (`year_month`, tutar) tanımlar veya günceller.<br>3. Sistem değişiklikleri kullanıcı sahipliği kontrolüyle veritabanına kaydeder.<br>4. Yeni giderler eklendikçe `%80` ve `%100` eşiklerinde arayüzde görsel uyarılar üretilir. | • Özel bir kategori silindiğinde ilişkili eski işlemler silinmez; `category_id = NULL` olarak güncellenip **"Diğer/Kategorisiz"** biçiminde korunur.<br>• Sistem varsayılan kategorisinin silinmesi engellenir (`403`/`400`).<br>• Limit tutarı `<= 0` ise kayıt reddedilir. |
| **UC-05: Aylık Tahmin ve Anomali İnceleme** | `FR-07`, `FR-08`, `NFR-05`, `NFR-06` | Kullanıcı oturum açmıştır ve geçmiş harcama kayıtları bulunmaktadır. | 1. Kullanıcı analiz/özet panelini açar.<br>2. `ForecastStrategy`, geçmiş harcamalardan günlük ortalama harcamayı ve ay sonu tahmini toplamını hesaplar.<br>3. `AnomalyStrategy`, kullanıcının geçmiş ortalamasının belirgin şekilde (standart sapma/eşik çarpanı) üzerindeki işlemleri belirler.<br>4. Arayüzde ay sonu projeksiyonu ile "Anormal" etiketli işlemler ve gerekçeleri listelenir. | • En az 1 aylık (veya yeterli gün sayısında) veri yoksa yanıltıcı tahmin üretilmez; kullanıcıya "yetersiz geçmiş veri" bilgilendirmesi gösterilir.<br>• Anormal harcama yoksa ilgili bölümde temiz durum mesajı gösterilir. |
| **UC-06: AI Asistan ile Tasarruf Analizi** | `FR-09`, `NFR-05`, `NFR-06`, `NFR-07`, `NFR-08`, `NFR-09` | Kullanıcı oturum açmıştır ve `ai_enabled = true` durumundadır. | 1. Kullanıcı sohbet arayüzüne bütçe sorusunu yazar (ör. *"Bu ay nerede kısabilirim?"*).<br>2. Sistem kullanıcının ham kimlik bilgilerini hariç tutarak yalnızca anonimleştirilmiş aylık/kategorik özet toplamları hazırlar (`NFR-08`, Risk `R-03`).<br>3. Sistem bu özet bağlamla `Gemini API`'yi çağırır (`<= 10 sn`) ve API kullanım/token metriklerini loglar (`NFR-09`).<br>4. Gerçek harcama toplamlarına dayalı kişiselleştirilmiş tasarruf önerisi kullanıcıya gösterilir. | • `ai_enabled = false` ise sohbet asistanı kapalı durum mesajı gösterir ve dış servis çağrısı yapılmaz.<br>• `Gemini API` erişilemezse veya zaman aşımına uğrarsa teknik stack trace yerine anlaşılır Türkçe uyarı gösterilir ve temel özet metriklerle kural tabanlı kısa öneri sunulur (`NFR-07`). |
| **UC-07: Grafikli Dönem Raporu Görüntüleme** | `FR-10`, `NFR-01`, `NFR-05`, `NFR-06` | Kullanıcı oturum açmıştır. | 1. Kullanıcı raporlar sayfasında tarih aralığı veya kategori filtresi seçer.<br>2. Sistem `TransactionRepository` üzerinden kullanıcıya ait dönemsel kategori dağılımı ve aylık gelir-gider toplamlarını sorgular.<br>3. Sonuçlar `< 300 ms` sorgu ve `< 1 sn` arayüz güncellemesi hedefiyle pasta/halka ve çubuk/çizgi grafiklerine dönüştürülür.<br>4. Kullanıcı grafikleri etkileşimli olarak inceler. | • Seçilen tarih aralığında hiç işlem yoksa boş grafik yerine anlaşılır boş durum (`empty state`) mesajı gösterilir.<br>• Başlangıç tarihi bitiş tarihinden büyükse kullanıcıya doğrulama uyarısı verilir. |
