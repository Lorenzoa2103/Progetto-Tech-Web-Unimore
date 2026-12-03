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
    path('staff/', views.StaffTransazioniListView.as_view(), name='staff_dashboard'),
    path('staff/transazione/<int:transazione_pk>/stato/', views.staff_aggiorna_stato, name='staff_aggiorna_stato'),
    path('staff/reso/<int:reso_pk>/gestisci/', views.staff_gestisci_reso, name='staff_gestisci_reso'),
    path('offerte/', views.gestione_offerte, name='gestione_offerte'),
]