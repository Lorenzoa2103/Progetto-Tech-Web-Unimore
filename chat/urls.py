from django.urls import path


from chat.views import chat_stanza


app_name="chat"

urlpatterns = [
    path('<int:articolo_pk>/', chat_stanza, name='chat_stanza')
    ]