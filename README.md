# Progetto
Progetto d'Esame di Tecnologie Web - mercato c2c

# Installazione e Avvio

## Dipendenze 
installare le dipendenze del progetto tramite pip:

1. creare il pipenv
```shell
pipenv install 
```
2. installare le dipendenze dal pipfile
```shell
pipenv sync
```



## DEMO: initcmds.py

Se si vuole formattare il DB o se è il primo avvio: 

```shell
python manage.py migrate
python manage.py shell -c "from Progetto.initcmds import init_db; init_db()"
```

admin:
```shell
python manage.py createsuperuser
```

entrare nel pipenv shell:
```shell
pipenv shell
```

runserver:
```shell
python manage.py runserver
```


Lanciando lo script si è popolato il DB con utenti, articoli e transazioni di esempio. Gli utenti creati sono:
- **staff_member** (gruppo staff)
- **Mario** (gruppo registrati)
- **Pietro** (gruppo registrati)
Password di tutti gli utenti: `password`
i. il login è *case_sensitive*.

Mario e pietro hanno articoli in vendita e uno storico di transazione e chat avvenuta tra di loro. 

*i. lo script fa utilizzo di immagini di esempio in `Progetto/static/` per popolare gli articoli (anche profile picture).
Se non erano presenti al momento dello script, potrebbe creare errori perchè ogni articolo deve avere minimo un immagine associata.
static/ è sul git
*


## unit test 
creati 3 black-box su OffertaForm + 3 su viste con Client in transizioni/tests.py
Per eseguire gli unit test:
```shell
python manage.py test transizioni.tests
```

## Architettura ASGI e Channel Layer
Il progetto adotta un'architettura **ibrida ASGI** basata su **Daphne** (`daphne` in cima a `INSTALLED_APPS`) e **Django Channels** (`ProtocolTypeRouter` + `AuthMiddlewareStack` in `Progetto/asgi.py`):
- Il traffico **HTTP** è gestito dal normale handler Django (`get_asgi_application()`), mantenendo sincrone le viste CBV/FBV e l'ORM su SQLite.
- Il traffico **WebSocket** (`ws/chat/<conversazione_pk>/` e `ws/notifiche/`) è gestito in modo asincrono tramite `AsyncWebsocketConsumer` (`ChatConsumer` e `NotificheConsumer`).
- Per la comunicazione tra viste sincrone e consumer WebSocket è configurato **`channels.layers.InMemoryChannelLayer`** in `Progetto/settings.py`: questa scelta non richiede l'installazione né l'avvio di un server Redis esterno in ambiente locale/d'esame (in un eventuale deploy multi-processo in produzione andrebbe sostituito con `channels_redis.core.RedisChannelLayer`).



# Utilizzo - Funzioni:

## Catalogo, Ricerca e Preferiti
Sfoglia gli annunci con filtri dinamici per categoria, marca, taglia, stato di usura, fascia di prezzo e ordinamento. 

La barra di ricerca integra l'autocompletamento AJAX e ogni utente registrato può salvare articoli nei preferiti in tempo reale.

## Pubblicazione, Offerte e Chat Live
Gli utenti registrati possono pubblicare annunci con fino a 5 immagini, inviare offerte al ribasso e gestirle dalla sezione dedicata.

Ogni articolo dispone di una chat in tempo reale (ASGI / WebSocket) legata agli articoli e di notifiche push persistenti tramite campanella in navbar.

## Portafoglio, Escrow, Resi e Staff
Ogni utente ha un portafoglio ricaricabile: all'acquisto l'importo viene scalato e accreditato al venditore alla conferma di ricezione. Completata la transazione è possibile lasciare recensioni reciproche o richiedere un reso entro 14 giorni, gestito dal gruppo Staff.

Gli utenti nel gruppo Staff hanno accesso a una dashboard dedicata per approvare/rifiutare resi e aggiornare lo stato delle transazioni (aggiornate automaticamente lo stesso).