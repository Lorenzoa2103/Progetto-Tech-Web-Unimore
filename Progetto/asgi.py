"""
ASGI config for Progetto project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.1/howto/deployment/asgi/
"""

"""
ProtocolTypeRouter (in asgi.py): smista il traffico in arrivo: "http" va al normale Django (urls.py), 
"websocket" va ai consumer tramite URLRouter(ws_urlpatterns).

AuthMiddlewareStack: porta la sessione/utente Django dentro il consumer (self.scope['user'], l'equivalente di request.user).
"""
import os
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from django.core.asgi import get_asgi_application


os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Progetto.settings')

django_asgi_app = get_asgi_application()

from chat.routing import ws_urlpatterns

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter(
            ws_urlpatterns #urls.py
        )
    ),
})