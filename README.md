# Yapay Zeka Destekli Kişisel Bütçe ve Harcama Takip Sistemi

## Backend Çalıştırma ve Test Komutları

Tüm komutlar `backend/` klasörü içerisinden (aktif `.venv` sanal ortamında) çalıştırılır:

### 1. Geliştirme Sunucusunu Başlatma
```bash
cd backend
uvicorn app.main:app --reload
```

### 2. Testleri Çalıştırma
```bash
cd backend
python -m pytest
```

## Frontend Çalıştırma Komutları

```bash
cd frontend && npm install && npm run dev
```
