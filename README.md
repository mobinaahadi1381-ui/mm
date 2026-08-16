# سامانه مدیریت هوشمند کتابخانه

پروژه‌ای کامل با جنگو (Django) شامل:

- ✅ **کاتالوگ عمومی کتاب‌ها** با جستجو و فیلتر دسته‌بندی
- ✅ **ثبت‌نام و ورود اعضا**، امانت گرفتن کتاب و مشاهده تاریخچه در پروفایل
- ✅ **پنل مدیریت کاملاً جداگانه** در آدرس `/manager/` مخصوص کتابداران (افزودن/ویرایش/حذف کتاب، دسته‌بندی، نویسنده، مدیریت امانت‌ها و اعضا)
- ✅ **پنل ادمین پیشرفته جنگو** در آدرس `/admin/` (به صورت خودکار فعال و سفارشی‌سازی‌شده)
- ✅ **دیتابیس واقعی و دائمی**: در لوکال SQLite، و روی سرور با PostgreSQL — هیچ داده‌ای با ری‌استارت یا دیپلوی مجدد از بین نمی‌رود
- ✅ رابط کاربری فارسی/راست‌به‌چپ با Bootstrap 5

---

## ۱) اجرای لوکال (روی سیستم خودتان)

```bash
# ۱. ساخت محیط مجازی
python -m venv venv
venv\Scripts\activate        # ویندوز
source venv/bin/activate     # مک/لینوکس

# ۲. نصب پکیج‌ها
pip install -r requirements.txt

# ۳. فایل .env.example را کپی و به نام .env ذخیره کنید (نیازی به تغییر نیست)
cp .env.example .env

# ۴. ساخت جدول‌های دیتابیس
python manage.py migrate

# ۵. ساخت حساب مدیر کل (سوپریوزر) برای دسترسی به /admin و /manager
python manage.py createsuperuser

# ۶. (اختیاری ولی پیشنهادی) افزودن چند کتاب و کاربر نمونه برای دمو
python manage.py seed_data

# ۷. اجرای سرور
python manage.py runserver
```

سپس در مرورگر باز کنید:
- سایت اصلی: http://127.0.0.1:8000/
- پنل مدیریت اختصاصی: http://127.0.0.1:8000/manager/  (باید با یوزری وارد شوید که `is_staff=True` باشد، یعنی همان سوپریوزر)
- پنل ادمین جنگو: http://127.0.0.1:8000/admin/

> نکته: کاربر نمونه‌ای که با `seed_data` ساخته می‌شود: `student1` / `Student@1234` (برای تست سمت کاربر عادی، نه مدیر).

---

## ۲) دیپلوی روی Render.com با دیتابیس دائمی PostgreSQL

⚠️ **مهم‌ترین نکته:** اگر فقط سرویس وب (Web Service) بسازید و از SQLite استفاده کنید، دیسک روی Render **موقتی (ephemeral)** است و با هر دیپلوی جدید یا ری‌استارت، تمام کتاب‌ها و کاربرانی که اضافه کرده‌اید **پاک می‌شوند**. برای ذخیره‌سازی دائمی و واقعی حتماً باید یک **دیتابیس PostgreSQL** جداگانه در Render بسازید.

### مرحله ۱: ساخت دیتابیس PostgreSQL
1. در داشبورد Render روی **New +** بزنید و **PostgreSQL** را انتخاب کنید.
2. یک نام دلخواه بدهید (مثلاً `smart-library-db`) و پلن Free را انتخاب کنید.
3. بعد از ساخته شدن، به تب دیتابیس بروید و مقدار **Internal Database URL** را کپی کنید.

### مرحله ۲: ساخت Web Service
1. **New +** → **Web Service** → مخزن گیت‌هاب پروژه را انتخاب کنید.
2. تنظیمات:
   - **Build Command:**
     ```
     pip install -r requirements.txt && python manage.py collectstatic --noinput
     ```
   - **Start Command:**
     ```
     gunicorn smartlib.wsgi:application
     ```
3. در بخش **Environment Variables** این متغیرها را اضافه کنید:
   | Key | Value |
   |---|---|
   | `SECRET_KEY` | یک رشته تصادفی طولانی و محرمانه |
   | `DEBUG` | `False` |
   | `ALLOWED_HOSTS` | `.onrender.com` |
   | `DATABASE_URL` | همان Internal Database URL مرحله قبل |

4. روی **Create Web Service** بزنید. Render به‌صورت خودکار `python manage.py migrate` را (به لطف خط `release` در فایل `Procfile`) قبل از هر دیپلوی اجرا می‌کند و جدول‌ها را در PostgreSQL می‌سازد.

### مرحله ۳: ساخت مدیر و داده‌های اولیه روی سرور
از تب **Shell** همان Web Service در Render:
```bash
python manage.py createsuperuser
python manage.py seed_data   # اختیاری، برای چند کتاب نمونه
```

از این پس هر کتابی که از پنل `/manager/` یا `/admin/` اضافه/حذف کنید، در دیتابیس PostgreSQL به‌صورت **دائمی** ذخیره می‌شود و با ری‌دیپلوی یا خواب رفتن سرویس (روی پلن رایگان) از بین نمی‌رود.

---

## ۳) ساختار پروژه

```
smart_library/
├── manage.py
├── requirements.txt
├── Procfile                 ← دستورات اجرا/مهاجرت برای Render
├── smartlib/                ← تنظیمات اصلی پروژه (settings, urls)
└── library/                 ← اپلیکیشن اصلی
    ├── models.py             ← Category, Author, Book, MemberProfile, Loan
    ├── views.py               ← صفحات عمومی + پنل مدیریت (/manager/)
    ├── forms.py
    ├── admin.py                ← تنظیمات پنل /admin/
    ├── templates/library/
    │   ├── home.html, book_detail.html, profile.html
    │   └── manager/            ← تمام صفحات پنل مدیریت جداگانه
    └── management/commands/seed_data.py
```

## ۴) نقش‌ها و دسترسی‌ها

- **کاربر عادی (عضو):** می‌تواند ثبت‌نام کند، کتاب جستجو کند و کتاب امانت بگیرد.
- **کتابدار/مدیر (`is_staff=True`):** به پنل `/manager/` و `/admin/` دسترسی دارد و می‌تواند کتاب/دسته‌بندی/نویسنده اضافه، ویرایش یا حذف کند و امانت‌ها را مدیریت کند.
- برای تبدیل یک کاربر عادی به مدیر: از پنل `/admin/` → Users → کاربر مورد نظر → تیک `Staff status` را بزنید.

## ۵) نکات فنی برای ارائه به استاد

- تمام عملیات افزودن/ویرایش/حذف کتاب مستقیماً روی دیتابیس رابطه‌ای (Relational Database) انجام می‌شود، نه فایل موقت یا حافظه.
- مدل `Loan` منطق امانت‌داری واقعی دارد: هنگام امانت گرفتن، `available_copies` کم می‌شود و هنگام بازگشت، دوباره زیاد می‌شود.
- محدودیت‌های منطقی پیاده‌سازی شده‌اند: حداکثر تعداد کتاب هم‌زمان هر عضو (`MAX_ACTIVE_LOANS_PER_MEMBER`) و مدت زمان امانت (`LOAN_PERIOD_DAYS`) در `settings.py` قابل تنظیم هستند.
