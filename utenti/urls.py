app_name="utenti"

from django.urls import path
from .views import RegisterView, ProfiloDetailView, ProfiloUpdateView, user_logout

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('profilo/', ProfiloDetailView.as_view(), name='profilo'),
    path('update/', ProfiloUpdateView.as_view(), name='profilo_update'),
    path('logout/', user_logout, name='logout'),
]