from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = 'library'

urlpatterns = [
    # عمومی
    path('', views.home, name='home'),
    path('book/<slug:slug>/', views.book_detail, name='book_detail'),
    path('book/<slug:slug>/borrow/', views.borrow_book, name='borrow_book'),
    path('profile/', views.profile, name='profile'),

    # احراز هویت
    path('accounts/login/', views.LibraryLoginView.as_view(), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('accounts/register/', views.register, name='register'),

    # پنل مدیریت جداگانه کتابداران
    path('manager/', views.manager_dashboard, name='manager_dashboard'),
    path('manager/books/', views.manager_book_list, name='manager_book_list'),
    path('manager/books/add/', views.manager_book_add, name='manager_book_add'),
    path('manager/books/<int:pk>/edit/', views.manager_book_edit, name='manager_book_edit'),
    path('manager/books/<int:pk>/delete/', views.manager_book_delete, name='manager_book_delete'),
    path('manager/categories/', views.manager_category_list, name='manager_category_list'),
    path('manager/categories/<int:pk>/delete/', views.manager_category_delete, name='manager_category_delete'),
    path('manager/authors/', views.manager_author_list, name='manager_author_list'),
    path('manager/authors/<int:pk>/delete/', views.manager_author_delete, name='manager_author_delete'),
    path('manager/loans/', views.manager_loan_list, name='manager_loan_list'),
    path('manager/loans/<int:pk>/return/', views.manager_loan_return, name='manager_loan_return'),
    path('manager/members/', views.manager_member_list, name='manager_member_list'),
]
