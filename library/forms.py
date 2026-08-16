from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User

from .models import Book, MemberProfile, Category, Author


class BootstrapFormMixin:
    """به همه فیلدهای فرم کلاس بوت‌استرپ اضافه می‌کند."""
    def _apply_bootstrap(self):
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-check-input')
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                widget.attrs.setdefault('class', 'form-select')
            else:
                widget.attrs.setdefault('class', 'form-control')


class RegisterForm(BootstrapFormMixin, UserCreationForm):
    first_name = forms.CharField(label='نام', required=True)
    last_name = forms.CharField(label='نام خانوادگی', required=True)
    email = forms.EmailField(label='ایمیل', required=True)
    student_id = forms.CharField(label='شماره دانشجویی / کد عضویت', required=False)
    phone_number = forms.CharField(label='شماره تماس', required=False)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'username', 'password1', 'password2']
        labels = {'username': 'نام کاربری'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            MemberProfile.objects.create(
                user=user,
                student_id=self.cleaned_data.get('student_id', ''),
                phone_number=self.cleaned_data.get('phone_number', ''),
            )
        return user


class LibraryAuthenticationForm(BootstrapFormMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class BookForm(BootstrapFormMixin, forms.ModelForm):
    new_author = forms.CharField(
        label='افزودن نویسنده جدید (اختیاری)', required=False,
        help_text='اگر نویسنده در لیست نیست، نام او را اینجا بنویسید.'
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()

    class Meta:
        model = Book
        fields = [
            'title', 'authors', 'category', 'isbn', 'publisher', 'publish_year',
            'language', 'page_count', 'description', 'cover',
            'total_copies', 'available_copies', 'is_active',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'authors': forms.SelectMultiple(attrs={'class': 'form-select', 'size': 5}),
        }

    def clean(self):
        cleaned = super().clean()
        total = cleaned.get('total_copies') or 0
        available = cleaned.get('available_copies') or 0
        if available > total:
            self.add_error('available_copies', 'تعداد نسخه‌های موجود نمی‌تواند از تعداد کل بیشتر باشد.')
        return cleaned

    def save(self, commit=True):
        book = super().save(commit=commit)
        new_author_name = self.cleaned_data.get('new_author')
        if new_author_name:
            author, _ = Author.objects.get_or_create(full_name=new_author_name.strip())
            book.authors.add(author)
        return book


class CategoryForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'slug']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class AuthorForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Author
        fields = ['full_name', 'bio']
        widgets = {'bio': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class BookSearchForm(forms.Form):
    q = forms.CharField(
        label='جستجو', required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'عنوان، نویسنده یا ناشر...'})
    )
    category = forms.ModelChoiceField(
        label='دسته‌بندی', queryset=Category.objects.all(), required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    only_available = forms.BooleanField(
        label='فقط کتاب‌های موجود', required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
