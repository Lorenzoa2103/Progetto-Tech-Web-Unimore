from django.test import TestCase

"""
3 test applicativi (black-box su OffertaForm: input validi, >= prezzo, <= 0 e non numerici).
3 test su viste utente con Client + reverse() (catalogo pubblico + filtro disponibili, 
    redirect anonimo su vista protetta, flusso acquisto/escrow con saldo insufficiente vs sufficiente e consistenza DB).
"""

from decimal import Decimal
from django.contrib.auth.models import Group, User
from django.test.client import Client
from django.urls import reverse

from catalogo.models import Articolo, Categoria
from transizioni.forms import OffertaForm
from transizioni.models import Transazione
from utenti.models import Profilo


class OffertaFormBlackBoxTests(TestCase):
    """3 test black-box sulla logica di validazione delle offerte (OffertaForm)."""

    def setUp(self):
        user = User.objects.create_user(username='venditore', password='password123')
        profilo = Profilo.objects.create(user=user)
        cat = Categoria.objects.create(nome='Vestiti', ha_marca=True, ha_taglia=True)
        self.articolo = Articolo.objects.create(
            venditore=profilo,
            categoria=cat,
            titolo='Giacca Vintage',
            descrizione='Ottime condizioni',
            marca='Levis',
            taglia='M',
            prezzo=Decimal('50.00'),
        )

    def test_offerta_valida(self):
        form = OffertaForm(self.articolo, {'prezzo_offerta': '35.00'})
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['prezzo_offerta'], Decimal('35.00'))

    def test_offerta_uguale_o_superiore_al_prezzo(self):
        for valore in ('50.00', '75.00'):
            form = OffertaForm(self.articolo, {'prezzo_offerta': valore})
            self.assertFalse(form.is_valid())
            self.assertIn('prezzo_offerta', form.errors)

    def test_offerta_zero_negativa_o_non_numerica(self):
        for valore in ('0', '-10.00', 'abc', ''):
            form = OffertaForm(self.articolo, {'prezzo_offerta': valore})
            self.assertFalse(form.is_valid())
            self.assertIn('prezzo_offerta', form.errors)


class VisteUtenteClientTests(TestCase):
    """3 test su viste utente tramite Client e reverse() (HTTP status, HTML e consistenza DB)."""

    def setUp(self):
        self.client = Client()
        gruppo_reg, _ = Group.objects.get_or_create(name='Registrati')

        self.venditore_user = User.objects.create_user(username='seller', password='password123')
        self.venditore_user.groups.add(gruppo_reg)
        self.venditore = Profilo.objects.create(user=self.venditore_user, credito=Decimal('0.00'))

        self.acquirente_user = User.objects.create_user(username='buyer', password='password123')
        self.acquirente_user.groups.add(gruppo_reg)
        self.acquirente = Profilo.objects.create(user=self.acquirente_user, credito=Decimal('20.00'))

        cat = Categoria.objects.create(nome='Oggetti', ha_marca=True, ha_taglia=False)
        self.art_disponibile = Articolo.objects.create(
            venditore=self.venditore,
            categoria=cat,
            titolo='Lampada Retro',
            descrizione='Funzionante',
            prezzo=Decimal('50.00'),
            stato_annuncio='Disponibile',
        )
        self.art_venduto = Articolo.objects.create(
            venditore=self.venditore,
            categoria=cat,
            titolo='Orologio Esaurito',
            descrizione='Già venduto',
            prezzo=Decimal('80.00'),
            stato_annuncio='Venduto',
        )

    def test_catalogo_pubblico_mostra_solo_disponibili(self):
        response = self.client.get(reverse('catalogo:articolo_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Lampada Retro')
        self.assertNotContains(response, 'Orologio Esaurito')

    def test_vista_protetta_redirect_anonimo(self):
        response = self.client.get(reverse('utenti:portafoglio'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_acquisto_escrow_saldo_insufficiente_e_sufficiente(self):
        self.client.login(username='buyer', password='password123')
        url_acquisto = reverse('transizioni:acquista_articolo', kwargs={'articolo_pk': self.art_disponibile.pk})

        # 1) Saldo insufficiente (20€ < 50€): redirect al portafoglio, nessuna transazione creata
        resp_ko = self.client.post(url_acquisto)
        self.assertRedirects(resp_ko, reverse('utenti:portafoglio'))
        self.art_disponibile.refresh_from_db()
        self.assertEqual(self.art_disponibile.stato_annuncio, 'Disponibile')
        self.assertEqual(Transazione.objects.count(), 0)

        # 2) Ricarica credito a 100€ e acquisto valido: articolo Venduto, credito scalato a 50€
        self.acquirente.credito = Decimal('100.00')
        self.acquirente.save()
        resp_ok = self.client.post(url_acquisto)
        self.assertRedirects(resp_ok, reverse('utenti:profilo'))
        self.art_disponibile.refresh_from_db()
        self.acquirente.refresh_from_db()
        self.assertEqual(self.art_disponibile.stato_annuncio, 'Venduto')
        self.assertEqual(self.acquirente.credito, Decimal('50.00'))
        self.assertEqual(Transazione.objects.count(), 1)