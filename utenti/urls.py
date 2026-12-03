app_name="utenti"

from django.urls import path
from .views import (
    RegisterView, 
    ProfiloDetailView, 
    ProfiloUpdateView, 
    ProfiloDeleteView, 
    VetrinaUtenteView,
    portafoglio,
    user_logout
)
    

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('profilo/', ProfiloDetailView.as_view(), name='profilo'),
    path('update/', ProfiloUpdateView.as_view(), name='profilo_update'),
    path('delete/', ProfiloDeleteView.as_view(), name='profilo_delete'),
    path('logout/', user_logout, name='logout'),
    path('<int:pk>/', VetrinaUtenteView.as_view(), name='vetrina'),
    path('portafoglio/', portafoglio, name='portafoglio'),
]