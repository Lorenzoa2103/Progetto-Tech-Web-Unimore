from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.utils import timezone

from catalogo.models import Articolo, Categoria, immaginiArticolo
from chat.models import Conversazione, Messaggio, Notifica
from transizioni.models import Offerta, Pacco, Recensione, Transazione
from utenti.models import Profilo


def init_db():
    """
    Popola in modo idempotente il DB simulando un utilizzo reale del marketplace:
    - Gruppi: 'Registrati', 'Staff'
    - Categorie: 'Oggetti', 'Vestiti', 'Videogiochi'
    - Utenti demo (password: 'password'): staff_member (Staff), Mario e Pietro (Registrati)
    - 3 articoli (2 di Pietro, 1 di Mario, uno per categoria) con immagini in static/articoli_imgs/
    - 1 ciclo completo di compravendita Mario -> Pietro (offerta accettata, transazione ricevuta,
      pacco, recensioni reciproche, conversazione con messaggi utente + sistema, notifiche).

    Uso da terminale (dopo `python manage.py migrate`):
        python manage.py shell -c "from Progetto.initcmds import init_db; init_db()"
    """
    # 1. Gruppi
    gruppo_reg, _ = Group.objects.get_or_create(name='Registrati')
    gruppo_staff, _ = Group.objects.get_or_create(name='Staff')

    # 2. Categorie
    categorie_default = [
        ('Oggetti', {'ha_marca': True, 'ha_taglia': False}),
        ('Vestiti', {'ha_marca': True, 'ha_taglia': True}),
        ('Videogiochi', {'ha_marca': False, 'ha_taglia': False}),
    ]
    cat_map = {}
    for nome, defaults in categorie_default:
        cat, created = Categoria.objects.get_or_create(nome=nome, defaults=defaults)
        if not created:
            cat.ha_marca = defaults['ha_marca']
            cat.ha_taglia = defaults['ha_taglia']
            cat.save()
        cat_map[nome] = cat

    # 3. Utenti e Profili (tutti con password = 'password')
    def _crea_utente(username, gruppo, bio, credito, foto_profilo=None):
        user, created = User.objects.get_or_create(
            username=username,
            defaults={'email': f'{username.lower()}@example.com'},
        )
        if created:
            user.set_password('password')
            user.save()
        user.groups.add(gruppo)
        profilo, _ = Profilo.objects.get_or_create(
            user=user,
            defaults={'bio': bio, 'credito': Decimal(credito), 'foto_profilo': foto_profilo},
        )
        if foto_profilo and not profilo.foto_profilo:
            profilo.foto_profilo = foto_profilo
            profilo.save()
        return user, profilo

    _staff_user, _staff_prof = _crea_utente(
        'staff_member', gruppo_staff,
        'Membro dello Staff — verifica spedizioni e richieste di reso.', '0.00'
    )
    mario_user, mario_prof = _crea_utente(
        'Mario', gruppo_reg,
        'Appassionato di abbigliamento vintage e arredamento retro.', '112.00',
        foto_profilo='static/propics/mario.png',
    )
    pietro_user, pietro_prof = _crea_utente(
        'Pietro', gruppo_reg,
        'Vendo vestiti curati e videogiochi Nintendo tenuti benissimo.', '88.00',
        foto_profilo='static/propics/pietro.png',
    )

    # 4. Immagini demo già versionate in static/articoli_imgs/
    img_giacca = 'static/articoli_imgs/giacca_denim.png'
    img_zelda = 'static/articoli_imgs/zelda_totk.png'
    img_lampada = 'static/articoli_imgs/lampada_vintage.png'

    # 5. Tre articoli (2 di Pietro, 1 di Mario — una categoria ciascuno)
    art_giacca, _ = Articolo.objects.get_or_create(
        titolo='Giacca Denim Vintage',
        venditore=pietro_prof,
        defaults={
            'categoria': cat_map['Vestiti'],
            'descrizione': 'Giacca in denim lavaggio medio, usata pochissimo e senza difetti.',
            'marca': "Levi's",
            'taglia': 'M',
            'stato_usura': 'Come nuovo',
            'prezzo': Decimal('45.00'),
            'stato_annuncio': 'Venduto',
        },
    )
    if not art_giacca.immagini_articolo.exists():
        immaginiArticolo.objects.create(articolo=art_giacca, immagine=img_giacca)

    art_zelda, _ = Articolo.objects.get_or_create(
        titolo='Zelda: Tears of the Kingdom',
        venditore=pietro_prof,
        defaults={
            'categoria': cat_map['Videogiochi'],
            'descrizione': 'Cartuccia originale per Nintendo Switch completa di custodia italiana.',
            'marca': '',
            'taglia': '',
            'stato_usura': 'Buono',
            'prezzo': Decimal('40.00'),
            'stato_annuncio': 'Disponibile',
        },
    )
    if not art_zelda.immagini_articolo.exists():
        immaginiArticolo.objects.create(articolo=art_zelda, immagine=img_zelda)
    art_zelda.preferiti.add(mario_prof)

    art_lampada, _ = Articolo.objects.get_or_create(
        titolo='Lampada da Tavolo Retro',
        venditore=mario_prof,
        defaults={
            'categoria': cat_map['Oggetti'],
            'descrizione': 'Lampada vintage anni 70 perfettamente funzionante, cavo sostituito di recente.',
            'marca': 'Artemide',
            'taglia': '',
            'stato_usura': 'Buono',
            'prezzo': Decimal('35.00'),
            'stato_annuncio': 'Disponibile',
        },
    )
    if not art_lampada.immagini_articolo.exists():
        immaginiArticolo.objects.create(articolo=art_lampada, immagine=img_lampada)

    # 6. Offerta accettata + Transazione completata Mario (acquirente) <- Pietro (venditore)
    Offerta.objects.get_or_create(
        articolo=art_giacca,
        acquirente=mario_prof,
        defaults={
            'prezzo_offerta': Decimal('38.00'),
            'stato': 'accettata',
        },
    )

    trans, _ = Transazione.objects.get_or_create(
        articolo=art_giacca,
        acquirente=mario_prof,
        venditore=pietro_prof,
        defaults={
            'prezzo_finale': Decimal('38.00'),
            'codice_tracciamento': 'IT9876543210',
            'stato': 'ricevuto',
            'data_ora_ricezione': timezone.now() - timedelta(days=2),
        },
    )

    Pacco.objects.get_or_create(
        transazione=trans,
        defaults={'peso': Decimal('0.85')},
    )

    # 7. Recensioni reciproche (Mario <-> Pietro)
    Recensione.objects.get_or_create(
        transazione=trans,
        autore=mario_prof,
        destinatario=pietro_prof,
        defaults={
            'voto': 5,
            'commento': 'Giacca perfetta come da descrizione, spedizione rapidissima!',
        },
    )
    Recensione.objects.get_or_create(
        transazione=trans,
        autore=pietro_prof,
        destinatario=mario_prof,
        defaults={
            'voto': 5,
            'commento': 'Acquirente serio, rapido e gentilissimo. Consigliato!',
        },
    )

    # 8. Conversazione + Messaggi (utente + sistema)
    conv, _ = Conversazione.objects.get_or_create(
        articolo=art_giacca,
        acquirente=mario_prof,
        defaults={'venditore': pietro_prof},
    )
    if not conv.messaggi.exists():
        messaggi_demo = [
            (mario_prof, pietro_prof, "Ciao Pietro! La giacca veste regolare? Riusciresti a fare 38€?"),
            (pietro_prof, mario_prof, "Ciao Mario, sì veste M regolare! Per 38€ va benissimo, manda pure l'offerta."),
            (None, None, "Offerta inviata da Mario: 38.00€"),
            (None, None, "Offerta di 38.00€ accettata dal venditore."),
            (None, None, "Articolo acquistato da Mario per 38.00€."),
            (None, None, "Pacco spedito dal venditore (tracking: IT9876543210)."),
            (None, None, "Ricezione confermata dall'acquirente. Transazione completata."),
        ]
        for mittente, destinatario, testo in messaggi_demo:
            Messaggio.objects.create(
                conversazione=conv,
                articolo=art_giacca,
                mittente=mittente,
                destinatario=destinatario,
                testo=testo,
            )

    # 9. Notifiche demo (alcune lette, una non letta per testare subito il badge campanella)
    if not Notifica.objects.filter(destinatario=pietro_user).exists():
        Notifica.objects.create(
            destinatario=pietro_user,
            testo="Nuova offerta per 'Giacca Denim Vintage' da Mario: 38.00€",
            url=f"/catalogo/{art_giacca.pk}/",
            letta=True,
        )
        Notifica.objects.create(
            destinatario=pietro_user,
            testo="Nuova transazione per 'Giacca Denim Vintage' da Mario: 38.00€",
            url=f"/catalogo/{art_giacca.pk}/",
            letta=False,
        )

    if not Notifica.objects.filter(destinatario=mario_user).exists():
        Notifica.objects.create(
            destinatario=mario_user,
            testo="La tua offerta di 38.00€ per 'Giacca Denim Vintage' è stata Accettata.",
            url=f"/catalogo/{art_giacca.pk}/",
            letta=True,
        )
        Notifica.objects.create(
            destinatario=mario_user,
            testo="Pietro ha confermato la spedizione di 'Giacca Denim Vintage' (IT9876543210).",
            url="/utenti/profilo/",
            letta=False,
        )

    print("init_db completato: gruppi, categorie, utenti demo, articoli e transazione di esempio pronti.")
