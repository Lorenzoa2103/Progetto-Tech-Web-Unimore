import json
from asgiref.sync import sync_to_async, async_to_sync

from django.db.models import Q
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.layers import get_channel_layer

from catalogo.models import Articolo
from .models import Messaggio, Notifica, Conversazione
"""
Consumer (AsyncWebsocketConsumer): è la "view" dei WebSocket; ha 3 eventi base: connect, receive, disconnect.
"""

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.conversazione_pk = self.scope['url_route']['kwargs']['conversazione_pk']
        self.room_group_name = f'chat_{self.conversazione_pk}'
        user = self.scope['user']
        if not user.is_authenticated or not await self.e_partecipante(user, self.conversazione_pk):
            await self.close()
            return
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        data = json.loads(text_data)
        message = data.get('message', '').strip()
        user = self.scope['user']
        if not message or not user.is_authenticated:
            return
        await self.salva_messaggio(user, self.conversazione_pk, message)
        await self.channel_layer.group_send(
            self.room_group_name,
            {'type': 'chat_message', 
             'username': user.username, 
             'message': message, 
             'is_system': False}
        )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'username': event.get('username', ''),
            'message': event['message'],
            'is_system': event.get('is_system', False),
        }))


    @sync_to_async
    def e_partecipante(self, user, conv_pk):
        return Conversazione.objects.filter(
            pk=conv_pk
        ).filter(Q(acquirente=user.profilo) | Q(venditore=user.profilo)).exists()

    
    @sync_to_async
    def salva_messaggio(self, user, conv_pk, testo):
        conv = Conversazione.objects.get(pk=conv_pk)
        mittente = user.profilo
        destinatario = conv.venditore if mittente == conv.acquirente else conv.acquirente
        Messaggio.objects.create(
            conversazione=conv, articolo=conv.articolo,
            mittente=mittente, destinatario=destinatario, testo=testo
        )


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
            'url': event.get('url', '')
        }))



def invia_notifica(user_id, testo, url=''): 
    """Funzione per inviare una notifica a un utente specifico. Crea la notifica nel database e invia un messaggio al gruppo WebSocket dell'utente. Url rende la notifica cliccabile e reindirizza l'utente alla pagina specificata."""
    url = str(url)  # Assicurati che l'URL sia una stringa, per evitare errore (__proxy__ is not JSON serializable) (- > reverse_lazy non restituisce una stringa ma un oggetto lazy __proxy__, che json.dumps / Channels non riesce a serializzare.) (cosi sia reverse che reverse lazy funzionano quando viene chiamata la funzione con url)
    Notifica.objects.create(destinatario_id=user_id, testo=testo, url=url) # crea la notifica nel database

    channel_layer = get_channel_layer()# ottieni il channel layer
    async_to_sync(channel_layer.group_send)( #converti la funzione asincrona in sincrona per inviare il messaggio al gruppo
        f"notifiche_{user_id}",
        {'type': 'notifica_message', 'testo': testo, 'url': url},
    )


#helper: crea o recupera la conversazzione, salva un  messaggio senza mittente e con due destinatari (acquirente e venditore) e invia la notifica a entrambi gli utenti
def crea_messaggio_sistema(articolo, acquirente, testo):
    """Salva un messaggio informativo di sistema (mittente=None) nella conversazione e lo invia live via WebSocket."""
    conv, _ = Conversazione.objects.get_or_create(
        articolo=articolo,
        acquirente=acquirente,
        defaults={'venditore': articolo.venditore},
    )
    Messaggio.objects.create(
        conversazione=conv,
        articolo=articolo,
        mittente=None,
        destinatario=None,
        testo=testo,
    )
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f'chat_{conv.pk}',
        {'type': 'chat_message', 'username': '', 'message': testo, 'is_system': True},
    )

    