# Corp loyihasi (DRF backend)

Onlayn kiyim do'koni: tayyor kiyimlar va kiyim patternlari (lekalo/chizma). Buyurtma va to'lov yo'q, faqat ko'rsatish (katalog).

## Tuzilma
- corp_drf_backend: Django 6 + DRF + PostgreSQL (psycopg 3), pip + requirements.txt. `corp_backend` (FastAPI) ning to'liq nusxasi
- corp_backend: xuddi shu API, FastAPI'da (eski, solishtirish uchun manba)
- corp_admin: Vite + React + TypeScript + React Router + React Query + axios (port 5000)
- corp_front: xuddi shu stack (port 8000)
- Portlar: DRF backend **8001** (`python manage.py runserver 8001`), sayt 8000, admin 5000.
  Ikkala front `VITE_API_URL=http://localhost:8001` ga ulanadi; `CORS_ALLOWED_ORIGINS` = localhost:8000 va :5000

## Backend arxitekturasi
config/{settings,urls}.py — `.env` (python-dotenv + `env_str/env_int/env_bool/env_list`), DB (dj-database-url, `postgres://...`)
apps/core/ — models (BaseModel, AliveManager, unique_alive, soft_delete_all), exceptions, pagination (Page), storage, services, utils (validate, slugify, unique_slug), views (ChildViewSet), management/commands (seed, make_thumbs, cleanup_uploads)
apps/<modul>/{models,serializers,services,views,urls}.py
Modullar: accounts (auth), categories (Gender, Season, Tag), clothes, patterns, favorites, downloads (yuklab olish so'rovlari), uploads, catalog (public), users
Modeli bor ilovalar `INSTALLED_APPS` da; catalog/uploads/users faqat view.

## Qoidalar
- API (yo'llar, JSON, xato formati, cookie'lar) `corp_backend` bilan BIR XIL qolsin. Frontlar o'zgarmasligi shart
- Yo'llar oxirida `/` yo'q: `APPEND_SLASH=False`, `SimpleRouter(trailing_slash=False)`, `lookup_value_regex = r"\d+"`
- Barcha modellar BaseModel'dan: id, created_at, updated_at, is_deleted, deleted_at, created_by/updated_by/deleted_by (FK users, `related_name="+"`)
- Soft delete hamma joyda: `Model.objects` faqat tiriklar (AliveManager), o'chirilganlar `Model.all_objects`. Filtrni qo'lda yozish shart emas, lekin `filter(tags__...)` kabi join'larda `tags__is_deleted=False` ni o'zingiz qo'shing
- O'chirish: `item.soft_delete(user)`; bolalari: `soft_delete_all(item.variants.all(), user)`
- Unique: `unique=True` emas, `Meta.constraints = [unique_alive("ustun")]`; "band" tekshiruvi `Model.objects.filter(...).exists()`
- Yozish amallari `@transaction.atomic` ichida (IntegrityError -> 409, tranzaksiya buzilmasin)
- So'rov: `data = validate(XInSerializer, request.data)` (dict qaytaradi; xato -> 422). Javob: alohida ModelSerializer
- Xatolar: `{"detail": "matn"}` — `BadRequest` (400), `Conflict` (409), `NotFound` (404), `TooLarge` (413). Validatsiya: 422 + `{"detail": [{"loc": ["body", ...], "msg", "type"}]}` (`apps/core/exceptions.py`)
- Ro'yxatlar `paginate(self, qs, serialize)` -> `{"items","total","limit","offset"}`, `limit` 1..100, `offset` >= 0, noto'g'ri -> 422. Kategoriyalar oddiy ro'yxat
- Qidiruv `name__icontains=q` (`%` va `_` ni Django o'zi escape qiladi)
- Ruxsatlar: `IsAdmin` (super_admin, operator), `IsSuperAdmin`, `IsAuthenticated`; katalog (ro'yxat va detail) hammaga ochiq (views_count `F()+1` bilan atomik); login faqat sevimlilar va yuklab olish so'rovi uchun
- Ishlatilayotgan kategoriya o'chirilmaydi (409): `categories/services.ensure_unused()`
- Rasmlar /media orqali ochiq (`config/urls.media`, + /media/thumbs/ WEBP, `thumb_url`); PDF private: admin `.../files/{id}/content` orqali, foydalanuvchi esa faqat admin ruxsatidan keyin `GET /download-requests/{id}/files/{file_id}` orqali
- Yuklab olish (`apps/downloads`): foydalanuvchi `POST /download-requests {pattern_id}` -> admin `PUT /admin/download-requests/{id} {status: approved|rejected}`. Ruxsat shu pattern uchun doimiy; rad etilgan so'rovni qayta yuborish mumkin (yana pending). Bitta user+pattern = bitta so'rov (`unique_alive`). Download fayl URL'lari hech qachon katalog javobida chiqmaydi (faqat `has_download`)
- Rasm/fayl `url` faqat /admin/uploads bergan formatda qabul qilinadi (`IMAGE_URL_RE`, `PDF_URL_RE`)
- Storage yo'llari har safar settings'dan o'qiladi (`public_dir()`, `private_dir()`), import paytida qotirilmaydi
- Auth: access token 15 daq (javobda faqat `access_token`, `token_type`; frontda faqat xotirada) + refresh token FAQAT httpOnly cookie'da (javobda emas!) — `X-App` bo'yicha `corp_admin_rt`/`corp_site_rt`, Path=/auth, DB'da hash, rotation, `rotated_at` + 30 s grace, `select_for_update`. Cookie view'lari (`CookieAuthView`) Bearer'ni tekshirmaydi, `AllowedOrigin` bilan Origin'ni tekshiradi. localStorage ishlatilmaydi
- 401 qaytishi kerak (403 emas): `JWTAuthentication.authenticate_header`; front 401'da refresh qiladi
- Lokalda hamma narsa `localhost` orqali, 127.0.0.1 bilan aralashtirilmaydi
- Pylance: Django avtomatik yaratadigan atributlar (`id`, `*_id`, teskari bog'lanishlar) modelda annotatsiya qilinadi (`gender_id: int`, `images: "models.Manager[ClothesImage]"`), managerlar `ClassVar[...]`
- Migratsiya: `python manage.py makemigrations`, keyin `python manage.py migrate`; moslik: `makemigrations --check`
- Seed: `python manage.py seed` (qayta ishga tushirish xavfsiz)
- Yetim fayllarni tozalash: `python manage.py cleanup_uploads` (ko'rish), `--delete` (o'chirish); eski rasmlarga thumbnail: `python manage.py make_thumbs`
- Testlar: `pytest` (pytest-django, alohida `test_<db>` bazasi, seed sessiyada bir marta); yangi funksiyaga test yozilsin
- Swagger: http://localhost:8001/docs (drf-spectacular); yangi view'ga `@extend_schema(tags=[...], request=..., responses=...)`

## Muloqot
- Javoblar o'zbek tilida, qadamma-qadam, qisqa
- Foydalanuvchi: Windows, cmd / Git Bash, VS Code

## Bog'liq loyihalar
corp_backend, corp_drf_backend, corp_admin, corp_front — alohida git repolar, lekin bitta tizim.
API javob/so'rov formati o'zgarsa, admin va front ham shu ishda moslashtiriladi (va ikkala backend bir xil qolsin); har biri o'z repo'siga commit/push.
`api/client.ts`, `api/session.ts`, `utils/errors.ts` ikkala frontda nusxa (farqi: `X-App`) — birini tuzatsangiz, ikkinchisini ham.

## FastAPI bilan ma'lum farqlar (front bunga bog'liq emas)
- Vaqtlar `TIME_ZONE` (+05:00) bilan qaytadi, UTC emas
- Ba'zi 404 xabarlari umumiy: "Topilmadi"; ichki validatsiya xabarlari inglizcha (DRF)

## Ma'lum kamchiliklar
Hozircha yo'q. Deploy hozircha kerak emas.
