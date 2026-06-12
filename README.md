# Custom Registration API

Django REST Framework asosida qurilgan foydalanuvchi autentifikatsiyasi va boshqaruvi uchun backend API loyihasi.

---

## Loyiha tuzilmasi

```
custom_registration/
├── apps/
│   ├── shared/          # Umumiy funksiyalar (Todo va boshqalar)
│   │   ├── migrations/
│   │   ├── admin.py
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   └── urls.py
│   └── user/            # Foydalanuvchi autentifikatsiyasi va boshqaruvi
│       ├── migrations/
│       ├── admin.py
│       ├── models.py
│       ├── serializers.py
│       ├── views.py
│       └── urls.py
└── config/              # Loyiha sozlamalari
```

---

## Texnologiyalar

- **Python 3.11**
- **Django** — web framework
- **Django REST Framework** — API yaratish uchun
- **Simple JWT** — JWT token orqali autentifikatsiya

---

## O'rnatish

```bash
# 1. Reponi klonlash
git clone https://github.com/username/custom_registration.git
cd custom_registration

# 2. Virtual muhit yaratish
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows

# 3. Kutubxonalarni o'rnatish
pip install -r requirements.txt

# 4. Migratsiyalarni bajarish
python manage.py migrate

# 5. Serverni ishga tushirish
python manage.py runserver
```

---

## API Endpointlari

### Autentifikatsiya

| Method | URL | Tavsif |
|--------|-----|--------|
| POST | `/api/user/signup/` | Yangi foydalanuvchi ro'yxatdan o'tkazish |
| POST | `/api/user/login/` | Tizimga kirish (JWT token olish) |
| POST | `/api/user/login-refresh/` | Access tokenni yangilash |
| POST | `/api/user/logout/` | Tizimdan chiqish |
| GET | `/api/user/verify/` | Email tasdiqlash |
| GET | `/api/user/new-verify/` | Yangi tasdiqlash kodi yuborish |

### Foydalanuvchi boshqaruvi

| Method | URL | Tavsif |
|--------|-----|--------|
| GET/PUT | `/api/user/profile/` | Profil ma'lumotlarini ko'rish va tahrirlash |
| PUT | `/api/user/change-user/` | Foydalanuvchi ma'lumotlarini yangilash |
| PUT | `/api/user/change-user-photo/` | Profil rasmini o'zgartirish |
| POST | `/api/user/forgot-password/` | Parolni tiklash so'rovini yuborish |
| POST | `/api/user/reset-password/` | Parolni tiklash |

### Todo

| Method | URL | Tavsif |
|--------|-----|--------|
| GET/POST | `/api/shared/todo/create/` | Todo ro'yxatini ko'rish va yangi todo yaratish |
| GET/PUT/DELETE | `/api/shared/todo/detail/<id>/` | Todo ma'lumotlarini ko'rish, tahrirlash, o'chirish |

---

## Autentifikatsiya

Himoyalangan endpointlarga so'rov yuborishda `Authorization` headerida JWT token yuborish kerak:

```
Authorization: Bearer <access_token>
```

---

## Muhit o'zgaruvchilari

`.env` fayl yaratib quyidagilarni sozlang:

```env
SECRET_KEY=your_secret_key
DEBUG=True
DATABASE_URL=sqlite:///db.sqlite3
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your_email@gmail.com
EMAIL_HOST_PASSWORD=your_password
```
cp .env.example .env
---

## Litsenziya

MIT License