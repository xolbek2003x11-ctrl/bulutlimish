# ExpressDelivery UZ — Yetkazib berish xizmati (19-variant)

**Fan:** Bulutli texnologiyalar (Mustaqil ish, 19-variant)

## Loyiha tuzilmasi
- `app.py` — Flask asosidagi veb-ilova (CRUD, SQLAlchemy ORM, mikroservis integratsiyasi va fallback)
- `pricing_service.py` — FastAPI asosidagi yetkazish narxini hisoblash mikroservisi (`/api/v1/calculate-price`)
- `templates/index.html` — Bootstrap 5 asosidagi boshqaruv interfeysi
- `Dockerfile` va `Dockerfile.pricing` — Konteyner obrazlari
- `docker-compose.yml` — PostgreSQL + Mikroservis + Asosiy ilova orkestratsiyasi
- `.github/workflows/deploy.yml` — GitHub Actions CI/CD konveyeri
- `tests/test_app.py` — Pytest avtomatik birlik testlari
- `benchmark.py` — 100 ta so'rovlik tezlik o'lchov skripti

## Ishga tushirish

### 1. Lokal muhitda (Monolit)
```bash
pip install -r requirements.txt
cp .env.example .env
python app.py
```
Windows PowerShell'da `.env` nusxasini olish uchun: `Copy-Item .env.example .env`
Brauzerda ochish: `http://127.0.0.1:5000`

### 2. Mikroservisni alohida ishga tushirish
```bash
uvicorn pricing_service:app --host 0.0.0.0 --port 8000
```
Swagger hujjati: `http://127.0.0.1:8000/docs`

### 3. Docker Compose orqali to'liq tizimni ko'tarish
```bash
cp .env.example .env
docker compose up --build
```

Compose PostgreSQL va narx hisoblash mikroservisi sog'lom holatga kelguncha kutadi.
Ilova `/health` endpointi orqali holatini bildiradi.

## Bulutga joylashtirish

`render.yaml` Render Blueprint orqali Docker asosidagi web service, PostgreSQL
va tasodifiy `SECRET_KEY` yaratishni sozlaydi. Render'da **New > Blueprint**
orqali ushbu repozitoriyni tanlang. Render bepul rejalari va PostgreSQL
saqlash muddati o'zgarishi mumkin; yaratishdan oldin platformadagi narx va
cheklovlarni tekshiring.

GitHub Actions har bir pull request va `main` ga push uchun testlarni va Docker
image build'ini bajaradi. Docker Hub'ga push va Render deploy webhook'i faqat
tegishli GitHub Actions secrets sozlanganda bajariladi:

- `DOCKER_USERNAME`
- `DOCKER_PASSWORD`
- `RENDER_DEPLOY_HOOK`

Deploy muvaffaqiyatsiz bo'lsa, Render Dashboard'dan oldingi deploy'ni qo'lda
rollback qiling; workflow avtomatik rollback qilmaydi.

## O'lchov

Narx hisoblashning monolit funksiyasi va FastAPI mikroservisining HTTP
so'rovlarini solishtirish uchun ikkala xizmatni ishga tushiring, so'ng:

```bash
python benchmark.py
```

Benchmark 100 ta so'rovning haqiqiy o'rtacha vaqtini chiqaradi; natijalar ishga
tushirish muhitiga qarab farq qiladi.
