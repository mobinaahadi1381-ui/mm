from .models import Book, Loan


def site_stats(request):
    """اطلاعات کوچک برای نمایش در نوار بالای سایت (تعداد کتاب‌ها و ...)."""
    try:
        return {
            'nav_total_books': Book.objects.filter(is_active=True).count(),
        }
    except Exception:
        # جدول‌ها هنوز مهاجرت نشده‌اند (مثلاً هنگام build اولیه)
        return {'nav_total_books': 0}
