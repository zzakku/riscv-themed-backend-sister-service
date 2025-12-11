# app/urls.py
from django.urls import path
from .views import ExecuteProgramView

urlpatterns = [
    path('api/execute/', ExecuteProgramView.as_view(), name='execute-program'),
]