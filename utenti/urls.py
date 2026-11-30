app_name="utenti"

from django.urls import path
from .views import RegisterView, ProfiloDetailView, ProfiloUpdateView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('profilo/', ProfiloDetailView.as_view(), name='profilo'),
    path('update/', ProfiloUpdateView.as_view(), name='profilo_update'),
]