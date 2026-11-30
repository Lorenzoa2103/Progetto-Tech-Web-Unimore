app_name="catalogo"
from django.urls import path

from .views import ArticoloCreateView

urlpatterns = [
    path('crea/', ArticoloCreateView.as_view(), name='articolo_create'),

]