from django.urls import path
from . import views

urlpatterns = [
    path('login', views.login_view, name='login'),
    path('home', views.home_view, name='home'),
    path('addBook', views.add_book_view, name='add_book'),
    path('deleteBook', views.delete_book_view, name='delete_book'),
]
