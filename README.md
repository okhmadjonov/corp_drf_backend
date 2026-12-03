# corp_drf_backend

Onlayn kiyim katalogining API'si: tayyor kiyimlar va kiyim patternlari (andozalar).
Buyurtma va to'lov yo'q — faqat katalog.

`corp_backend` (FastAPI) ning Django REST Framework'dagi to'liq nusxasi. **API bir xil**
(yo'llar, JSON formati, xato formati, cookie'lar), shuning uchun `corp_admin` va `corp_front`
kodi o'zgarmaydi.

| Ilova | Port |
|---|---|
| corp_drf_backend (API) | **8001** |
| corp_front (sayt) | 8000 |
| corp_admin | 5000 |

Ikkala frontning `.env` faylida: `VITE_API_URL=http://localhost:8001`.

## Texnologiyalar
Django 6 · Django REST Framework · PostgreSQL (psycopg 3) · PyJWT · Pillow · drf-spectacular · pytest-django

## Ishga tushirish

```bash
python -m venv .venv
.venv\Scripts\activate               # Windows cmd  (Git Bash: source .venv/Scripts/activate)
pip install -r requirements-dev.txt

copy .env.example .env               # DATABASE_URL, SECRET_KEY, SUPERADMIN_* ni to'ldiring
python manage.py migrate
python manage.py seed                # rollar, jinslar, fasllar, super admin
python manage.py runserver 8001      # http://localhost:8001/docs
```

`DATABASE_URL` formati: `postgres://postgres:PAROL@localhost:5432/corp_drf_db`.
`SECRET_KEY` kamida 32 belgi bo'lsin (`python -c "import secrets; print(secrets.token_urlsafe(50))"`).

## Testlar

```bash
pytest
```

pytest-django `test_<baza>` nomli **alohida** bazani o'zi yaratadi va oxirida o'chiradi.
Ish bazangizga tegmaydi. PostgreSQL foydalanuvchisida `CREATE DATABASE` huquqi bo'lishi kerak.

## Foydali buyruqlar

| Buyruq | Vazifasi |
|---|---|
| `python manage.py makemigrations` | Model o'zgarganda migratsiya yaratish |
| `python manage.py makemigrations --check` | Modellar va migratsiyalar mosligini tekshirish |
| `python manage.py seed` | Boshlang'ich ma'lumotlar (qayta ishga tushirish xavfsiz) |
| `python manage.py make_thumbs` | Eski rasmlarga thumbnail yaratish |
| `python manage.py cleanup_uploads [--delete]` | Hech qayerda ishlatilmagan fayllarni topish/o'chirish |

## Tuzilma

```
config/          settings, urls (+ /media, /docs, /openapi.json, /health)
apps/core/       BaseModel (soft delete, unique_alive), Page, xato formati, storage,
                 ChildViewSet (variant/rasm/fayl uchun umumiy CRUD), management buyruqlari
apps/accounts/   Role, User, RefreshToken, JWT, cookie auth  -> /auth/*
apps/categories/ Gender, Season, Tag                          -> /genders /seasons /tags
apps/clothes/    Clothes, ClothingVariant, ClothesImage       -> /admin/clothes
apps/patterns/   Pattern, PatternFile                         -> /admin/patterns
apps/catalog/    ommaviy katalog (modelsiz)                    -> /clothes /patterns
apps/favorites/  FavoriteClothes, FavoritePattern             -> /favorites
apps/downloads/  DownloadRequest (PDF uchun admin ruxsati)    -> /download-requests, /admin/download-requests
apps/uploads/    fayl yuklash (modelsiz)                       -> /admin/uploads
apps/users/      foydalanuvchilarni boshqarish (super_admin)   -> /admin/users
tests/           pytest-django
```

Har modulda: `models.py` → `serializers.py` (so'rov `*InSerializer` va javob) →
`services.py` (biznes mantiq) → `views.py` → `urls.py`.

## Asosiy qoidalar
- **Soft delete**: hech narsa bazadan o'chirilmaydi, `is_deleted = true` bo'ladi.
  `Model.objects` faqat tirik yozuvlarni qaytaradi (o'chirilganlar: `Model.all_objects`).
  Kiyim o'chirilsa — variant va rasmlari ham; pattern o'chirilsa — fayllari ham.
- **Unique faqat tirik qatorlarda** (`unique_alive()` → `UniqueConstraint(condition=...)`):
  o'chirilgan yozuvning login/slug/SKU/nomini qayta ishlatish mumkin. Buzilsa → `409`.
- **Ishlatilayotgan** jins/fasl/tegni o'chirib bo'lmaydi — `409`.
- **Rollar**: `super_admin` (hammasi), `operator` (katalog), `user` (sayt).
  Ro'yxatdan o'tgan har kim `user` bo'ladi.
- **Mehmon** ro'yxatlarni ham, batafsil sahifani ham ko'radi (`views_count` atomik oshadi).
- **Yuklab olish**: pattern PDF'ini olish uchun foydalanuvchi so'rov yuboradi, admin ruxsat beradi
  (shu pattern uchun doimiy) yoki rad etadi. Fayl faqat ruxsatdan keyin beriladi.
- **Fayllar**: rasmlar `/media` orqali ochiq (+ `/media/thumbs/` da 480px WEBP nusxa);
  PDF'lar yopiq, faqat admin `GET /admin/patterns/{id}/files/{file_id}/content` orqali ko'radi.
  Rasm/fayl `url` faqat `/admin/uploads` bergan formatda qabul qilinadi.
- **Auth**: access token (15 daq) javobda keladi (`{"access_token", "token_type"}`), frontend uni
  faqat xotirada saqlaydi. Refresh token (7 kun) **faqat httpOnly cookie**'da (`Path=/auth`,
  `SameSite=Lax`), bazada hash, har ishlatilganda almashtiriladi. Admin va sayt `X-App: admin|site`
  sarlavhasi bilan alohida cookie oladi (`corp_admin_rt` / `corp_site_rt`). Cookie endpoint'lari
  `Origin`ni `CORS_ORIGINS` bilan tekshiradi (CSRF). Almashtirilgan token 30 s ichida qayta kelsa
  (ikki tab) — faqat access token beriladi; keyinroq kelsa — barcha sessiyalar yopiladi.
- **Xato formati** FastAPI'dagidek: `{"detail": "matn"}`; validatsiya → `422` va
  `{"detail": [{"loc": ["body", "maydon"], "msg": "...", "type": "..."}]}`.
- **Ro'yxatlar** `{"items", "total", "limit", "offset"}` qaytaradi (`?limit=1..100&offset=0`).
- **Lokalda** frontlar va API bir xil host'da bo'lsin: `localhost` (127.0.0.1 bilan aralashtirmang,
  aks holda brauzer cookie'ni yubormaydi). Production (https) da `COOKIE_SECURE=true`.
