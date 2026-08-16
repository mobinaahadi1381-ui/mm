from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.views import LoginView
from django.core.paginator import Paginator
from django.db.models import Q, Count, F
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from .forms import (
    RegisterForm, BookForm, CategoryForm, AuthorForm, BookSearchForm, LibraryAuthenticationForm
)
from .models import Book, Category, Author, Loan, MemberProfile


# ---------------------------------------------------------------------------
# صفحات عمومی (کاتالوگ کتابخانه)
# ---------------------------------------------------------------------------

def home(request):
    form = BookSearchForm(request.GET or None)
    books = Book.objects.filter(is_active=True).select_related('category').prefetch_related('authors')

    if form.is_valid():
        q = form.cleaned_data.get('q')
        category = form.cleaned_data.get('category')
        only_available = form.cleaned_data.get('only_available')
        if q:
            books = books.filter(
                Q(title__icontains=q) | Q(authors__full_name__icontains=q) | Q(publisher__icontains=q)
            ).distinct()
        if category:
            books = books.filter(category=category)
        if only_available:
            books = books.filter(available_copies__gt=0)

    paginator = Paginator(books, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    categories = Category.objects.annotate(book_count=Count('books')).order_by('name')

    return render(request, 'library/home.html', {
        'form': form,
        'page_obj': page_obj,
        'categories': categories,
    })


def book_detail(request, slug):
    book = get_object_or_404(Book.objects.prefetch_related('authors'), slug=slug, is_active=True)
    already_borrowed = False
    if request.user.is_authenticated:
        already_borrowed = Loan.objects.filter(
            book=book, member=request.user, status=Loan.STATUS_ACTIVE
        ).exists()
    return render(request, 'library/book_detail.html', {
        'book': book,
        'already_borrowed': already_borrowed,
    })


class LibraryLoginView(LoginView):
    template_name = 'registration/login.html'
    authentication_form = LibraryAuthenticationForm


def register(request):
    if request.user.is_authenticated:
        return redirect('library:home')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'ثبت‌نام با موفقیت انجام شد. خوش آمدید!')
            return redirect('library:home')
    else:
        form = RegisterForm()
    return render(request, 'registration/register.html', {'form': form})


@login_required
def profile(request):
    loans = Loan.objects.filter(member=request.user).select_related('book').order_by('-borrowed_at')
    return render(request, 'library/profile.html', {'loans': loans})


@login_required
def borrow_book(request, slug):
    book = get_object_or_404(Book, slug=slug, is_active=True)

    active_loans_count = Loan.objects.filter(member=request.user, status=Loan.STATUS_ACTIVE).count()
    already_has = Loan.objects.filter(book=book, member=request.user, status=Loan.STATUS_ACTIVE).exists()

    if request.method == 'POST':
        if already_has:
            messages.warning(request, 'شما در حال حاضر این کتاب را در امانت دارید.')
        elif not book.is_available:
            messages.error(request, 'در حال حاضر نسخه‌ای از این کتاب موجود نیست.')
        elif active_loans_count >= settings.MAX_ACTIVE_LOANS_PER_MEMBER:
            messages.error(request, f'شما بیش از {settings.MAX_ACTIVE_LOANS_PER_MEMBER} کتاب فعال دارید.')
        else:
            due = (timezone.now() + timedelta(days=settings.LOAN_PERIOD_DAYS)).date()
            Loan.objects.create(book=book, member=request.user, due_date=due)
            Book.objects.filter(pk=book.pk).update(available_copies=F('available_copies') - 1)
            messages.success(request, f'کتاب «{book.title}» با موفقیت امانت گرفته شد. موعد بازگشت: {due}')
        return redirect('library:book_detail', slug=slug)

    return redirect('library:book_detail', slug=slug)


# ---------------------------------------------------------------------------
# پنل مدیریت جداگانه (فقط برای کتابداران / staff)  →  آدرس‌ها زیر /manager/
# ---------------------------------------------------------------------------

def is_librarian(user):
    return user.is_authenticated and user.is_staff


@user_passes_test(is_librarian, login_url='library:login')
def manager_dashboard(request):
    context = {
        'total_books': Book.objects.count(),
        'total_copies': sum(Book.objects.values_list('total_copies', flat=True)),
        'total_members': MemberProfile.objects.count(),
        'active_loans': Loan.objects.filter(status=Loan.STATUS_ACTIVE).count(),
        'overdue_loans': Loan.objects.filter(
            status=Loan.STATUS_ACTIVE, due_date__lt=timezone.now().date()
        ).count(),
        'recent_loans': Loan.objects.select_related('book', 'member').order_by('-borrowed_at')[:8],
    }
    context['active'] = 'dashboard'
    return render(request, 'library/manager/dashboard.html', context)


@user_passes_test(is_librarian, login_url='library:login')
def manager_book_list(request):
    q = request.GET.get('q', '')
    books = Book.objects.select_related('category').prefetch_related('authors').order_by('-created_at')
    if q:
        books = books.filter(Q(title__icontains=q) | Q(isbn__icontains=q))
    paginator = Paginator(books, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'library/manager/book_list.html', {'page_obj': page_obj, 'q': q, 'active': 'books'})


@user_passes_test(is_librarian, login_url='library:login')
def manager_book_add(request):
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            book = form.save(commit=False)
            book.created_by = request.user
            book.save()
            form.save_m2m()
            messages.success(request, f'کتاب «{book.title}» با موفقیت اضافه و به‌طور دائم در دیتابیس ذخیره شد.')
            return redirect('library:manager_book_list')
    else:
        form = BookForm(initial={'total_copies': 1, 'available_copies': 1})
    return render(request, 'library/manager/book_form.html', {'form': form, 'mode': 'add', 'active': 'books'})


@user_passes_test(is_librarian, login_url='library:login')
def manager_book_edit(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES, instance=book)
        if form.is_valid():
            form.save()
            messages.success(request, f'کتاب «{book.title}» به‌روزرسانی شد.')
            return redirect('library:manager_book_list')
    else:
        form = BookForm(instance=book)
    return render(request, 'library/manager/book_form.html', {'form': form, 'mode': 'edit', 'book': book, 'active': 'books'})


@user_passes_test(is_librarian, login_url='library:login')
def manager_book_delete(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        title = book.title
        book.delete()
        messages.success(request, f'کتاب «{title}» برای همیشه از دیتابیس حذف شد.')
        return redirect('library:manager_book_list')
    return render(request, 'library/manager/book_confirm_delete.html', {'book': book, 'active': 'books'})


@user_passes_test(is_librarian, login_url='library:login')
def manager_category_list(request):
    categories = Category.objects.annotate(book_count=Count('books')).order_by('name')
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'دسته‌بندی اضافه شد.')
            return redirect('library:manager_category_list')
    else:
        form = CategoryForm()
    return render(request, 'library/manager/category_list.html', {'categories': categories, 'form': form, 'active': 'categories'})


@user_passes_test(is_librarian, login_url='library:login')
def manager_category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        category.delete()
        messages.success(request, 'دسته‌بندی حذف شد.')
    return redirect('library:manager_category_list')


@user_passes_test(is_librarian, login_url='library:login')
def manager_author_list(request):
    authors = Author.objects.annotate(book_count=Count('books')).order_by('full_name')
    if request.method == 'POST':
        form = AuthorForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'نویسنده اضافه شد.')
            return redirect('library:manager_author_list')
    else:
        form = AuthorForm()
    return render(request, 'library/manager/author_list.html', {'authors': authors, 'form': form, 'active': 'authors'})


@user_passes_test(is_librarian, login_url='library:login')
def manager_author_delete(request, pk):
    author = get_object_or_404(Author, pk=pk)
    if request.method == 'POST':
        author.delete()
        messages.success(request, 'نویسنده حذف شد.')
    return redirect('library:manager_author_list')


@user_passes_test(is_librarian, login_url='library:login')
def manager_loan_list(request):
    status = request.GET.get('status', 'active')
    loans = Loan.objects.select_related('book', 'member').order_by('-borrowed_at')
    if status == 'active':
        loans = loans.filter(status=Loan.STATUS_ACTIVE)
    elif status == 'returned':
        loans = loans.filter(status=Loan.STATUS_RETURNED)
    paginator = Paginator(loans, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'library/manager/loan_list.html', {'page_obj': page_obj, 'status': status, 'active': 'loans'})


@user_passes_test(is_librarian, login_url='library:login')
def manager_loan_return(request, pk):
    loan = get_object_or_404(Loan, pk=pk)
    if request.method == 'POST' and loan.status == Loan.STATUS_ACTIVE:
        loan.mark_returned()
        messages.success(request, f'بازگشت کتاب «{loan.book.title}» ثبت شد.')
    return redirect('library:manager_loan_list')


@user_passes_test(is_librarian, login_url='library:login')
def manager_member_list(request):
    members = MemberProfile.objects.select_related('user').order_by('-joined_at')
    return render(request, 'library/manager/member_list.html', {'members': members, 'active': 'members'})
