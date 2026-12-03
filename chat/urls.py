from django.urls import path


from chat.views import avvia_chat, chat_list, chat_stanza, elimina_chat, segna_notifiche_lette


app_name="chat"

urlpatterns = [
    path('', chat_list, name='chat_list'),
    path('avvia/<int:articolo_pk>/', avvia_chat, name='avvia_chat'),
    path('<int:conversazione_pk>/', chat_stanza, name='chat_stanza'),
    path('<int:conversazione_pk>/elimina/', elimina_chat, name='elimina_chat'),
    path('notifiche/lette/', segna_notifiche_lette, name='segna_notifiche_lette'),
]