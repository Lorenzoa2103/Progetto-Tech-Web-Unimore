from django.urls import path


from chat.views import chat_stanza, segna_notifiche_lette


app_name="chat"

urlpatterns = [
    path('<int:articolo_pk>/', chat_stanza, name='chat_stanza'),
    path('notifiche/lette/', segna_notifiche_lette, name='segna_notifiche_lette')
    ]