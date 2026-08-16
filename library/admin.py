from django.contrib import admin
from .models import Category, Author, Book, MemberProfile, Loan

admin.site.site_header = 'پنل مدیریت سامانه هوشمند کتابخانه'
admin.site.site_title = 'مدیریت کتابخانه'
admin.site.index_title = 'خوش آمدید'


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ('full_name',)
    search_fields = ('full_name',)


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'total_copies', 'available_copies', 'is_active', 'created_at')
    list_filter = ('category', 'is_active', 'language')
    search_fields = ('title', 'isbn', 'publisher')
    prepopulated_fields = {'slug': ('title',)}
    filter_horizontal = ('authors',)
    autocomplete_fields = ('authors',)
    readonly_fields = ('created_by', 'created_at', 'updated_at')

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(MemberProfile)
class MemberProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'student_id', 'phone_number', 'joined_at')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'student_id')


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ('book', 'member', 'borrowed_at', 'due_date', 'status', 'returned_at')
    list_filter = ('status',)
    search_fields = ('book__title', 'member__username')
    actions = ['mark_as_returned']

    @admin.action(description='علامت‌گذاری به عنوان بازگردانده‌شده')
    def mark_as_returned(self, request, queryset):
        for loan in queryset.filter(status=Loan.STATUS_ACTIVE):
            loan.mark_returned()
