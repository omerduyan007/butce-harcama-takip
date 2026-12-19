# Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi

Bireysel kullanıcıların gelir ve gider hareketlerini yönetebildiği, kategori bazlı veya genel aylık bütçe limitleri tanımlayıp eşik uyarıları alabildiği, doğal dille hızlı harcama girişi yapabildiği ve harcama tahmini/anomali analizleri görüntüleyebildiği katmanlı web uygulamasıdır.

---

## Temel Özellikler

- **Kimlik Doğrulama ve İzolasyon (`FR-01`, `NFR-01`):** `bcrypt` parola hash'leme, `60 dk` geçerli Bearer JWT oturumu ve tüm veri erişim sorgularında `user_id` sahiplik filtresi.
- **Gelir/Gider ve Kategori Yönetimi (`FR-02`, `FR-03`):** Kuruş (`INTEGER`) tabanlı kesin tutar saklama, TL (`Decimal`, en fazla 2 ondalık basamak) API girişi/çıkışı, sistem varsayılan kategorileri + kullanıcıya özel kategoriler (`ON DELETE SET NULL` ile kategori silinince işlemler **"Diğer / Kategorisiz"** olarak korunur).
- **Aylık Bütçe Limitleri ve Uyarılar (`FR-04`):** Genel veya gider kategorisi bazlı aylık limitler; harcama `%80` eşiğini aşınca `WARNING`, `%100` eşiğini aşınca `EXCEEDED` uyarısı (`Observer` deseni ile senkron yanıt).
- **Doğal Dille Harcama Girişi ve Yedek Sağlayıcı (`FR-05`, `NFR-07`, `NFR-08`):** Türkçe serbest metinden (`"dün markette 250 TL harcadım"`) tutar, tarih ve kategori ayrıştırma; **kullanıcı onayı olmadan veritabanına yazılmaz**. Gemini API zaman aşımına (`<= 10 sn`) veya hataya düşerse `RuleBasedProvider` yedeğine geçer. E-posta/telefon maskeleme ve kullanıcı ayarından (`ai_enabled`) AI kapatma desteği bulunur.
- **Tahmin, Anomali ve Raporlar (`FR-07`, `FR-08`, `FR-10`):** Son 3 ayın hareketli ortalamasıyla gelecek ay harcama tahmini (`MovingAverageForecastStrategy`), Z-skoru (`z > 2`, en az 5 geçmiş kayıt) ile anormal harcama tespiti (`ZScoreAnomalyStrategy` + `AnomalyObserver`), aylık gelir/gider/net özeti ve kategori dağılımı yatay çubuk grafiği.

---

## Teknoloji Yığını

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2, SQLite (`PRAGMA foreign_keys=ON`), Pydantic v2, PyJWT, bcrypt, `google-genai`, pytest
- **Frontend:** React 19, Vite 6, `react-router-dom` 7, saf CSS (ek UI veya grafik kütüphanesi yok)

---

## Klasör Yapısı

```text
butce-harcama-takip/
├── docs/
│   ├── SRS.md
│   ├── ARCHITECTURE.md
│   ├── PROTOTYPE_SCOPE.md
│   ├── PATTERNS_IN_CODE.md
│   ├── PRINCIPLES_AUDIT.md
│   ├── TEST_REPORT.md
│   ├── REPORT_DRAFT.md
│   └── diagrams/
│       ├── 01-usecase.md
│       ├── 02-er.md
│       ├── 03-class.md
│       └── 04-sequence.md
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/            # config.py, database.py, security.py
│   │   ├── api/             # dependencies.py ve routers/
│   │   ├── schemas/         # Pydantic istek/yanıt şemaları
│   │   ├── models/          # SQLAlchemy ORM modelleri
│   │   ├── repositories/    # Soyut arayüzler ve SQLAlchemy gerçeklemeleri
│   │   ├── services/        # Auth, Category, Transaction, Budget, Report, ai/, analytics/
│   │   └── observers/       # DomainEventBus, BudgetAlertObserver, AnomalyObserver
│   └── tests/               # unit/, integration/ ve test_auth_and_models.py
├── frontend/
│   └── src/
│       ├── api/             # client.js, auth.js, categories.js, transactions.js, budgets.js, ai.js, reports.js
│       ├── context/         # AuthContext.jsx
│       ├── components/      # Layout, ProtectedRoute, TransactionForm, TransactionList, AlertBannerList, NaturalLanguageEntry, CategoryManager
│       ├── pages/           # LoginPage, RegisterPage, TransactionsPage, BudgetPage, ReportsPage
│       └── styles/          # app.css
├── requirements.txt
└── README.md
```

---

## Kurulum

### 1. Backend Sanal Ortam ve Bağımlılıklar

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Ortam Değişkenleri (`.env`)

Proje kök dizininde `.env` dosyası oluşturun (`JWT_SECRET` zorunludur; `GEMINI_API_KEY` boş bırakılırsa sistem otomatik olarak kural tabanlı `RuleBasedProvider` ile çalışır):

```env
JWT_SECRET=buraya_anahtar
GEMINI_API_KEY=buraya_anahtar
GEMINI_MODEL=gemini-3.5-flash-lite
```

> **Güvenlik Notu:** Gerçek anahtarları asla sürüm kontrolüne (`git`) eklemeyin.

---

## Çalıştırma

### Backend (FastAPI)

```bash
cd backend
uvicorn app.main:app --reload
```

API varsayılan olarak `http://127.0.0.1:8000` adresinde çalışır (`/docs` üzerinden Swagger arayüzüne erişilebilir).

### Frontend (React + Vite)

```bash
cd frontend && npm install && npm run dev
```

Arayüz `http://localhost:5173` adresinde açılır (`backend/app/main.py` yalnızca bu adres için CORS izni verir).

---

## Testler

Tüm backend testleri bellek içi SQLite veritabanı ve sahte AI sağlayıcılarıyla (gerçek Gemini API çağrısı yapılmadan) çalışır:

```bash
cd backend
python -m pytest
```

Ayrıntılı test dökümü için bkz. [docs/TEST_REPORT.md](docs/TEST_REPORT.md).

---

## Prototip Kapsamı

Bu uygulama, 10 günlük prototip süresi için kapsamlandırılmış çalışan bir dikey dilimdir:
- `FR-01`..`FR-05` tam olarak; `FR-07`, `FR-08` ve `FR-10` sadeleştirilmiş biçimde uygulanmıştır.
- `FR-09` (Tasarruf Önerisi ve Sohbet Asistanı) prototip kapsamı dışındadır ve gelecek çalışma olarak bırakılmıştır.

Kapsam tablosu ve demo senaryoları için bkz. [docs/PROTOTYPE_SCOPE.md](docs/PROTOTYPE_SCOPE.md).  
SOLID, DRY, KISS, YAGNI, düşük bağımlılık ve yüksek uyum ilkelerinin kod bazlı denetimi için bkz. [docs/PRINCIPLES_AUDIT.md](docs/PRINCIPLES_AUDIT.md).
