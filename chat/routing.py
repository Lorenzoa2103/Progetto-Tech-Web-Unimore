from django import urls
from django.urls import path
from . import consumers

urlpatterns = [
    path('ws/chat/<int:articolo_pk>/', consumers.ChatConsumer.as_asgi()),
    path('ws/notifiche/', consumers.NotificheConsumer.as_asgi()),
]