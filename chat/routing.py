from django.urls import path
from . import consumers
"""
ASGI gestisce sia HTTP sia WebSocket (ws://, connessione aperta bidirezionale in tempo reale con async/await)
"""
ws_urlpatterns = [
    path('ws/chat/<int:conversazione_pk>/', consumers.ChatConsumer.as_asgi()),
    path('ws/notifiche/', consumers.NotificheConsumer.as_asgi()),
]