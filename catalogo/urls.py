app_name="catalogo"
from django.urls import path

from .views import ArticoloCreateView, ArticoloListView, ArticoloDetailView, ArticoloUpdateView, ArticoloDeleteView, PreferitiListView, toggle_preferito

urlpatterns = [
    path('crea/', ArticoloCreateView.as_view(), name='articolo_create'),
    path('', ArticoloListView.as_view(), name='articolo_list'),
    path('immagini/<int:pk>/', ArticoloListView.as_view(), name='articolo_immagini'),
    path('<int:pk>/', ArticoloDetailView.as_view(), name='articolo_detail'),
    path('<int:pk>/modifica/', ArticoloUpdateView.as_view(), name='articolo_update'),
    path('<int:pk>/elimina/', ArticoloDeleteView.as_view(), name='articolo_delete'),
    path('preferiti/', PreferitiListView.as_view(), name='preferiti_list'),
    path('<int:pk>/preferito/', toggle_preferito, name='toggle_preferito'),
]