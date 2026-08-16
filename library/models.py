from datetime import timedelta

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Category(models.Model):
    name = models.CharField('نام دسته‌بندی', max_length=100, unique=True)
    slug = models.SlugField('اسلاگ', max_length=120, unique=True, allow_unicode=True)

    class Meta:
        verbose_name = 'دسته‌بندی'
        verbose_name_plural = 'دسته‌بندی‌ها'
        ordering = ['name']

    def __str__(self):
        return self.name


class Author(models.Model):
    full_name = models.CharField('نام نویسنده', max_length=150)
    bio = models.TextField('بیوگرافی', blank=True)

    class Meta:
        verbose_name = 'نویسنده'
        verbose_name_plural = 'نویسندگان'
        ordering = ['full_name']

    def __str__(self):
        return self.full_name


class Book(models.Model):
    title = models.CharField('عنوان کتاب', max_length=250)
    slug = models.SlugField('اسلاگ', max_length=280, unique=True, allow_unicode=True, blank=True)
    authors = models.ManyToManyField(Author, verbose_name='نویسندگان', related_name='books')
    category = models.ForeignKey(
        Category, verbose_name='دسته‌بندی', related_name='books',
        on_delete=models.SET_NULL, null=True, blank=True
    )
    isbn = models.CharField('شابک (ISBN)', max_length=20, blank=True, unique=True, null=True)
    description = models.TextField('توضیحات', blank=True)
    publisher = models.CharField('ناشر', max_length=150, blank=True)
    publish_year = models.PositiveIntegerField('سال انتشار', null=True, blank=True)
    language = models.CharField('زبان', max_length=50, default='فارسی')
    page_count = models.PositiveIntegerField('تعداد صفحات', null=True, blank=True)
    cover = models.ImageField('تصویر جلد', upload_to='covers/', blank=True, null=True)

    total_copies = models.PositiveIntegerField('تعداد کل نسخه‌ها', default=1)
    available_copies = models.PositiveIntegerField('نسخه‌های موجود', default=1)

    is_active = models.BooleanField('فعال / قابل نمایش', default=True)
    created_at = models.DateTimeField('تاریخ ثبت', auto_now_add=True)
    updated_at = models.DateTimeField('آخرین ویرایش', auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name='ثبت‌شده توسط',
        on_delete=models.SET_NULL, null=True, blank=True, related_name='books_added'
    )

    class Meta:
        verbose_name = 'کتاب'
        verbose_name_plural = 'کتاب‌ها'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            base_slug = slugify(self.title, allow_unicode=True) or 'book'
            slug = base_slug
            i = 1
            while Book.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                i += 1
                slug = f'{base_slug}-{i}'
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('library:book_detail', kwargs={'slug': self.slug})

    @property
    def is_available(self):
        return self.available_copies > 0


class MemberProfile(models.Model):
    """اطلاعات تکمیلی برای هر کاربر عضو کتابخانه."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, verbose_name='کاربر',
        on_delete=models.CASCADE, related_name='member_profile'
    )
    student_id = models.CharField('شماره دانشجویی / کد عضویت', max_length=50, blank=True)
    phone_number = models.CharField('شماره تماس', max_length=20, blank=True)
    address = models.CharField('آدرس', max_length=250, blank=True)
    joined_at = models.DateTimeField('تاریخ عضویت', auto_now_add=True)

    class Meta:
        verbose_name = 'پروفایل عضو'
        verbose_name_plural = 'پروفایل اعضا'

    def __str__(self):
        return f'{self.user.get_full_name() or self.user.username}'


class Loan(models.Model):
    STATUS_ACTIVE = 'active'
    STATUS_RETURNED = 'returned'
    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'در حال امانت'),
        (STATUS_RETURNED, 'بازگردانده‌شده'),
    ]

    book = models.ForeignKey(Book, verbose_name='کتاب', on_delete=models.CASCADE, related_name='loans')
    member = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name='عضو',
        on_delete=models.CASCADE, related_name='loans'
    )
    borrowed_at = models.DateTimeField('تاریخ امانت', auto_now_add=True)
    due_date = models.DateField('موعد بازگشت')
    returned_at = models.DateTimeField('تاریخ بازگشت', null=True, blank=True)
    status = models.CharField('وضعیت', max_length=10, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name='تحویل توسط کتابدار',
        on_delete=models.SET_NULL, null=True, blank=True, related_name='loans_issued'
    )

    class Meta:
        verbose_name = 'رکورد امانت'
        verbose_name_plural = 'رکوردهای امانت'
        ordering = ['-borrowed_at']

    def __str__(self):
        return f'{self.book.title} → {self.member}'

    def save(self, *args, **kwargs):
        if not self.due_date:
            self.due_date = (timezone.now() + timedelta(days=settings.LOAN_PERIOD_DAYS)).date()
        super().save(*args, **kwargs)

    @property
    def is_overdue(self):
        return self.status == self.STATUS_ACTIVE and self.due_date < timezone.now().date()

    def mark_returned(self):
        self.status = self.STATUS_RETURNED
        self.returned_at = timezone.now()
        self.save(update_fields=['status', 'returned_at'])
        Book.objects.filter(pk=self.book_id).update(
            available_copies=models.F('available_copies') + 1
        )
