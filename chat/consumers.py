import json
from asgiref.sync import sync_to_async, async_to_sync

from channels.generic.websocket import AsyncWebsocketConsumer
from channels.layers import get_channel_layer

from catalogo.models import Articolo
from .models import Messaggio
"""
Consumer (AsyncWebsocketConsumer): è la "view" dei WebSocket; ha 3 eventi base: connect, receive, disconnect.
"""

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.articolo_pk = self.scope['url_route']['kwargs']['articolo_pk']
        self.room_group_name = f'chat_{self.articolo_pk}'

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
       await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data = None, bytes_data = None):
        data = json.loads(text_data)
        message = data.get('message', '').strip()
        user = self.scope['user']

        if not message or not user.is_authenticated:
            return

        await self.salva_messaggio(user, self.articolo_pk, message)

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'username': user.username,
                'message': message,
            }
        )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'username' : event['username'],
            'message' : event['message']
        }))

    @sync_to_async
    def salva_messaggio(self, user, articolo_pk, testo):
        articolo = Articolo.objects.get(pk=articolo_pk)
        mittente = user.profilo
        destinatario = articolo.venditore

        if mittente == articolo.venditore:
            ultimo = Messaggio.objects.filter(articolo=articolo).exclude(mittente=mittente).last()
            if ultimo:
                destinatario = ultimo.mittente

        Messaggio.objects.create(articolo=articolo, mittente=mittente, destinatario=destinatario, testo=testo)


class NotificheConsumer(AsyncWebsocketConsumer):
    async def connect(self):
            user = self.scope['user']
            if not user.is_authenticated:
                await self.close()
                return
            self.group_name = f'notifiche_{user.id}'

            await self.channel_layer.group_add(self.group_name, self.channel_name)
            await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def notifica_message(self, event):
        await self.send(text_data=json.dumps({
            'testo': event['testo'],
        }))


def invia_notifica(user_id, testo):
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f"notifiche_{user_id}",
        {'type': 'notifica_message', 'testo': testo},
    )

    