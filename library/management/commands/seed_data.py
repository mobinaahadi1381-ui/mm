from django.core.management.base import BaseCommand
from django.contrib.auth.models import User

from library.models import Category, Author, Book, MemberProfile


class Command(BaseCommand):
    help = 'داده‌های نمونه (دسته‌بندی، نویسنده، کتاب) را برای دمو در دیتابیس می‌سازد.'

    def handle(self, *args, **options):
        categories = {}
        for name in ['رمان', 'علمی', 'تاریخی', 'روانشناسی', 'کودک و نوجوان']:
            cat, _ = Category.objects.get_or_create(name=name)
            categories[name] = cat
            self.stdout.write(f'دسته‌بندی: {name}')

        authors = {}
        for name in ['صادق هدایت', 'جلال آل‌احمد', 'یوستین گردر', 'دیل کارنگی', 'فرزانه بذرافشان']:
            author, _ = Author.objects.get_or_create(full_name=name)
            authors[name] = author
            self.stdout.write(f'نویسنده: {name}')

        books_data = [
            {
                'title': 'بوف کور', 'authors': ['صادق هدایت'], 'category': 'رمان',
                'publisher': 'انتشارات نگاه', 'publish_year': 1315, 'total_copies': 3, 'available_copies': 3,
                'description': 'یکی از مهم‌ترین آثار ادبیات داستانی مدرن ایران.',
            },
            {
                'title': 'دنیای سوفی', 'authors': ['یوستین گردر'], 'category': 'علمی',
                'publisher': 'نشر نی', 'publish_year': 1370, 'total_copies': 2, 'available_copies': 2,
                'description': 'رمانی آموزشی درباره تاریخ فلسفه غرب.',
            },
            {
                'title': 'آیین دوست‌یابی', 'authors': ['دیل کارنگی'], 'category': 'روانشناسی',
                'publisher': 'انتشارات جامی', 'publish_year': 1385, 'total_copies': 4, 'available_copies': 4,
                'description': 'کتابی کلاسیک در حوزه روابط انسانی و ارتباطات.',
            },
            {
                'title': 'غرب‌زدگی', 'authors': ['جلال آل‌احمد'], 'category': 'تاریخی',
                'publisher': 'انتشارات فردوس', 'publish_year': 1341, 'total_copies': 2, 'available_copies': 1,
                'description': 'نقدی معروف بر تأثیرات فرهنگ غرب بر جامعه ایران.',
            },
            {
                'title': 'قصه‌های شب', 'authors': ['فرزانه بذرافشان'], 'category': 'کودک و نوجوان',
                'publisher': 'کانون پرورش فکری', 'publish_year': 1395, 'total_copies': 5, 'available_copies': 5,
                'description': 'مجموعه‌ای از قصه‌های دلنشین برای کودکان.',
            },
        ]

        for data in books_data:
            book, created = Book.objects.get_or_create(
                title=data['title'],
                defaults={
                    'category': categories[data['category']],
                    'publisher': data['publisher'],
                    'publish_year': data['publish_year'],
                    'total_copies': data['total_copies'],
                    'available_copies': data['available_copies'],
                    'description': data['description'],
                }
            )
            if created:
                for a_name in data['authors']:
                    book.authors.add(authors[a_name])
                self.stdout.write(self.style.SUCCESS(f'کتاب افزوده شد: {book.title}'))
            else:
                self.stdout.write(f'کتاب از قبل وجود دارد: {book.title}')

        # یک عضو نمونه (دانشجو)
        if not User.objects.filter(username='student1').exists():
            student = User.objects.create_user(
                username='student1', password='Student@1234',
                first_name='علی', last_name='رضایی', email='student1@example.com'
            )
            MemberProfile.objects.create(user=student, student_id='9812345', phone_number='09120000000')
            self.stdout.write(self.style.SUCCESS('کاربر نمونه ساخته شد → username: student1 | password: Student@1234'))

        self.stdout.write(self.style.SUCCESS('داده‌های نمونه با موفقیت ایجاد شدند.'))
