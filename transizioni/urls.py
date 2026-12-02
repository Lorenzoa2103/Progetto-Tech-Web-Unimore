from django.urls import path
from . import views

app_name="transizioni"

urlpatterns = [
    path('invia_offerta/<int:articolo_pk>/', views.invia_offerta, name='invia_offerta'),
    path('offerta/<int:offerta_pk>/gestisci/', views.gestisci_offerta, name='gestisci_offerta'),
    path('acquista/<int:articolo_pk>/', views.acquista_articolo, name='acquista_articolo'),
    path('spedisci/<int:transazione_pk>/', views.conferma_spedizione, name='conferma_spedizione'),
    path('ricevi/<int:transazione_pk>/', views.conferma_ricezione, name='conferma_ricezione'),
    path('reso/<int:transazione_pk>/', views.RichiestaResoCreateView.as_view(), name='reso_create'),
    path('recensione/<int:transazione_pk>/', views.RecensioneCreateView.as_view(), name='recensione_create'),
]