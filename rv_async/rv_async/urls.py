# rv_async/urls.py
from django.urls import path, include

urlpatterns = [
    path('', include('app.urls')),
]