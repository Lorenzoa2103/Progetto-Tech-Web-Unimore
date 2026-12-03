from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, ListView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages

from catalogo.models import Articolo
from catalogo.views import GroupRequiredMixin
from chat.consumers import invia_notifica, crea_messaggio_sistema
from transizioni.models import Offerta, Recensione, RichiestaReso, Transazione, Pacco
from .forms import OffertaForm, RecensioneForm, RichiestaResoForm




@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists())
def acquista_articolo(request, articolo_pk):
    articolo = get_object_or_404(Articolo, pk=articolo_pk)
    if articolo.stato_annuncio != 'Disponibile' or articolo.venditore == request.user.profilo:
        messages.error(request, "Articolo non acquistabile.") 
        return redirect('catalogo:articolo_detail', pk=articolo.pk) 

    offerta_accettata = Offerta.objects.filter(articolo = articolo, acquirente = request.user.profilo, stato='accettata').first()
    if(offerta_accettata):
        prezzo_finale=offerta_accettata.prezzo_offerta 
    else: prezzo_finale=articolo.prezzo

    # gestione portafoglio: se il credito dell'utente è minore del prezzo finale, non può acquistare l'articolo e riceve una notifica informativa
    # altrimenti, scala il prezzo dal credito e salva su db
    profilo = request.user.profilo
    if profilo.credito < prezzo_finale:
        invia_notifica(
            request.user.id,
            f"Saldo insufficiente ({profilo.credito}€) per acquistare '{articolo.titolo}' ({prezzo_finale}€). Ricarica il portafoglio!",
            url=reverse_lazy('utenti:portafoglio')
        )
        messages.error(request, "Saldo insufficiente! Ricarica il portafoglio.")
        return redirect('utenti:portafoglio')
    profilo.credito -= prezzo_finale
    profilo.save()


    # creazione della transazione nel db
    Transazione.objects.create(articolo=articolo,
                                acquirente=request.user.profilo,
                                  venditore=articolo.venditore,
                                    prezzo_finale=prezzo_finale,
                                      stato='approvato')


    crea_messaggio_sistema(articolo, request.user.profilo, 
                           f"Articolo acquistato da {request.user.username} per {prezzo_finale}€.")

    #invia notifica al venditore dell'articolo che è stata effettuata una transazione
    invia_notifica(articolo.venditore.user.id, f"Nuova transazione per l'articolo '{articolo.titolo}' da {request.user.username}: {prezzo_finale}€", url=reverse_lazy('catalogo:articolo_detail', kwargs={'pk': articolo.pk})) 

    #invia notifica a tutti gli utenti che hanno messo l'articolo nei preferiti che l'articolo è stato venduto
    for profilo in articolo.preferiti.all():
        if profilo != request.user.profilo:
            invia_notifica(
                profilo.user.id,
                f"L'articolo '{articolo.titolo}' nei tuoi preferiti è stato venduto.",
                url=reverse_lazy('catalogo:articolo_detail', kwargs={'pk': articolo.pk})
            )
    
    articolo.stato_annuncio = 'Venduto'
    articolo.save()
    messages.success(request, f"Acquisto completato per {prezzo_finale} €!")
    return redirect('utenti:profilo')



@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists())
def conferma_spedizione(request, transazione_pk):
    if request.method != 'POST':
        messages.error(request, "Metodo non consentito. Utilizzare POST per confermare la spedizione.")
        return redirect('utenti:profilo')
    
    transazione = get_object_or_404(Transazione, pk=transazione_pk)

    if transazione.venditore != request.user.profilo or transazione.stato != 'approvato':
        messages.error(request, "Transazione non approvata o accesso negato.")
        return redirect('utenti:profilo')

    cod = request.POST.get('codice_tracciamento').strip()
    try: 
        peso = Decimal(request.POST.get('peso'))
    except InvalidOperation:
        peso = Decimal('0')

    if not cod or peso <= 0:
        messages.error(request, "Codice tracciamento o peso non validi.")
        return redirect('utenti:profilo')

    Pacco.objects.create(
        transazione=transazione,
        peso=peso
    )
    transazione.codice_tracciamento=cod
    transazione.stato='spedito'
    transazione.save()

    crea_messaggio_sistema(transazione.articolo, transazione.acquirente, 
                           f"Pacco spedito dal venditore (tracking: {cod}).")
    messages.success(request, "Spedizione confermata!")
    return redirect('utenti:profilo')



@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists())
def conferma_ricezione(request, transazione_pk):
    transazione = get_object_or_404(Transazione, pk=transazione_pk)

    if transazione.acquirente != request.user.profilo or transazione.stato != 'spedito':
        messages.error(request, "Transazione non spedita o accesso negato.")
        return redirect('utenti:profilo')

    transazione.stato = 'ricevuto'
    transazione.data_ora_ricezione = timezone.now()
    transazione.save()

    # quando l'oggetto è ricevuto, accredita al venditore il credito sul suo portafoglio
    venditore = transazione.venditore
    venditore.credito += transazione.prezzo_finale
    venditore.save()

    crea_messaggio_sistema(transazione.articolo, transazione.acquirente,"Ricezione confermata dall'acquirente. Transazione completata.") #mess nella chat
    messages.success(request, "Ricezione confermata! Credito accreditato al venditore.") #mess di successo 
    return redirect('utenti:profilo')




class RecensioneCreateView(LoginRequiredMixin, GroupRequiredMixin, CreateView):
    model= Recensione
    form_class = RecensioneForm
    template_name = 'transizioni/recensioni_reso.html'
    extra_context = {'titolo': 'Lascia una Recensione', 'sottotitolo': 'crea la recensione', 'bottone': 'Invia Recensione'}
    success_url = reverse_lazy('utenti:profilo')
    
    def form_valid(self, form):
        transazione_pk = self.kwargs['transazione_pk']
        transazione = get_object_or_404(Transazione, pk=transazione_pk)

        if transazione.stato == 'ricevuto':
            if self.request.user.profilo != transazione.acquirente and self.request.user.profilo != transazione.venditore:
                messages.error(self.request, "Non puoi lasciare una recensione per questa transazione.")
                return redirect('utenti:profilo')

            #se è gia stata lasciata una recensione, non si può lasciare un'altra recensione
            if Recensione.objects.filter(transazione=transazione, autore=self.request.user.profilo).exists():
                messages.error(self.request, "Hai già lasciato una recensione per questa transazione.")
                return redirect('utenti:profilo')
        


            #se l'utente è l'acquirente, allora l'autore della recensione è l'acquirente e il destinatario è il venditore, altrimenti viceversa
            if self.request.user.profilo == transazione.acquirente:
                form.instance.autore = transazione.acquirente
                form.instance.destinatario = transazione.venditore
            else:
                form.instance.autore = transazione.venditore
                form.instance.destinatario = transazione.acquirente

            form.instance.transazione = transazione
        else:
            messages.error(self.request, "Non puoi lasciare una recensione per questa transazione.")
            return redirect('utenti:profilo')
        return super().form_valid(form)


class RichiestaResoCreateView(LoginRequiredMixin, GroupRequiredMixin, CreateView):
    model = RichiestaReso
    form_class = RichiestaResoForm
    template_name = 'transizioni/recensioni_reso.html'
    extra_context = {'titolo': 'Richiesta di Reso', 'sottotitolo' : 'crea il reso' , 'bottone': 'Invia Richiesta'}
    success_url = reverse_lazy('utenti:profilo')

    def form_valid(self, form):
        transazione_pk = self.kwargs['transazione_pk']
        transazione = get_object_or_404(Transazione, pk=transazione_pk)

        #se sono passati meno di 14 giorni dalla ricezione dell'articolo, allora l'acquirente può richiedere il reso
        if (transazione.acquirente == self.request.user.profilo 
            and transazione.stato == 'ricevuto' 
            and transazione.data_ora_ricezione 
            and timezone.now() <= transazione.data_ora_ricezione + timedelta(days=14)
            and not transazione.richieste_reso.exists()):  # Controlla se esiste già una richiesta di reso per questa transazione

            form.instance.transazione = transazione
            pacco = getattr(transazione, 'pacco', None)
            if pacco:
                form.instance.pacco = pacco
            else:
                messages.error(self.request, "Non è possibile richiedere il reso. Nessun pacco associato alla transazione.")
                return redirect('utenti:profilo')
        else: 
            messages.error(self.request, "Non è possibile richiedere il reso in questo momento.")
            return redirect('utenti:profilo')

        response = super().form_valid(form)
        crea_messaggio_sistema(
            self.object.transazione.articolo,
            self.object.transazione.acquirente,
            f"Richiesta di reso inviata: {self.object.motivo}"
        )
        return response

    



class StaffTransazioniListView(LoginRequiredMixin, GroupRequiredMixin, ListView):
    group_required = 'Staff'
    model = Transazione
    template_name = 'transizioni/staff_dashboard.html'
    context_object_name = 'transazioni'

    def get_queryset(self):
        return Transazione.objects.select_related('articolo', 'acquirente__user', 'venditore__user', 'pacco').order_by('-data_ora_transazione')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['richieste_reso'] = RichiestaReso.objects.select_related('transazione__articolo', 'pacco').order_by('-data_richiesta_reso')
        return context



@login_required
@user_passes_test(lambda u: u.groups.filter(name='Staff').exists())
def staff_aggiorna_stato(request, transazione_pk):
    transazione = get_object_or_404(Transazione, pk=transazione_pk)

    if request.method == 'POST':
        nuovo_stato = request.POST.get('stato')
        if nuovo_stato in ['approvato', 'spedito', 'ricevuto', 'annullato', 'reso']:
            transazione.stato = nuovo_stato
            if nuovo_stato == 'reso' or nuovo_stato == 'annullato':
                transazione.articolo.stato_annuncio = 'Disponibile'
                transazione.articolo.save()
            transazione.save()
            return redirect('transizioni:staff_dashboard')
        else:
            messages.error(request, "Stato non valido. Utilizzare uno stato consentito.")
            return redirect('transizioni:staff_dashboard')
    else:
        messages.error(request, "Metodo non consentito. Utilizzare POST per aggiornare lo stato.")
        return redirect('transizioni:staff_dashboard')


@login_required
@user_passes_test(lambda u: u.groups.filter(name='Staff').exists())
def staff_gestisci_reso(request, reso_pk):
    reso = get_object_or_404(RichiestaReso, pk=reso_pk)

    if request.method == 'POST':
        decisione = request.POST.get('valutazione_staff')
        if decisione not in ('approvata', 'rifiutata'):
            messages.error(request, "Decisione dello staff non valida.")
            return redirect('transizioni:staff_dashboard')
        reso.valutazione_staff = decisione
        reso.save()

        crea_messaggio_sistema(reso.transazione.articolo, reso.transazione.acquirente, 
                                           f"Richiesta di reso {decisione} dallo Staff.")
        
        if decisione == 'approvata':
            articolo = reso.transazione.articolo  #fetch dell articolo associato alla transazione del reso
            articolo.stato_annuncio = 'Disponibile'
            articolo.save()

            # rimborso del credito all'acquirente, scalandolo dal venditore
            trans = reso.transazione
            trans.acquirente.credito += trans.prezzo_finale
            trans.acquirente.save()
            if trans.stato == 'ricevuto': #scala dal venditore solo se l'acquirente aveva ricevuto il pacco (che è li dove viene accreditato il guadagno)
                trans.venditore.credito -= trans.prezzo_finale
                trans.venditore.save()
            
            
            
            
            trans.delete() #rimuove la transazione dal db
            messages.success(request, "Richiesta di reso approvata e transazione annullata. Credito rimborsato all'acquirente.")

        return redirect('transizioni:staff_dashboard')



@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists()) #funziona lambda: ritorna u come utente filtrato
def invia_offerta(request, articolo_pk):
    articolo = get_object_or_404(Articolo, pk=articolo_pk)
    if request.method == 'POST':
        if articolo.stato_annuncio != 'Disponibile' or request.user.profilo == articolo.venditore:
            messages.error(request, "Articolo non disponibile o acquirente == venditore")
            return redirect('catalogo:articolo_detail', pk=articolo.pk)

        form = OffertaForm(articolo, request.POST)
        if form.is_valid():
            Offerta.objects.create( #crea l'entry nel db
                articolo=articolo,
                acquirente=request.user.profilo,
                prezzo_offerta=form.cleaned_data['prezzo_offerta'],
            )

            crea_messaggio_sistema(articolo, request.user.profilo, 
                                   f"Offerta inviata da {request.user.username}: {form.cleaned_data['prezzo_offerta']}€")


            invia_notifica(articolo.venditore.user.id, f"Nuova offerta per l'articolo '{articolo.titolo}' da {request.user.username}: {form.cleaned_data['prezzo_offerta']}€", url=reverse_lazy('catalogo:articolo_detail', kwargs={'pk': articolo.pk}))
        else:
            messages.error(request, "Offerta non valida: inserisci un prezzo > 0 e inferiore al prezzo dell'articolo.")
            
        return redirect('catalogo:articolo_detail', pk=articolo.pk)
    else:
        messages.error(request, "Metodo non consentito. Utilizzare POST per inviare un'offerta.")
        return redirect('catalogo:articolo_detail', pk=articolo.pk)



@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists())
def gestisci_offerta(request, offerta_pk):
    offerta = get_object_or_404(Offerta, pk=offerta_pk)
    if request.method == 'POST':
        if offerta.articolo.venditore != request.user.profilo or offerta.articolo.stato_annuncio != 'Disponibile':
            messages.error(request, "Accesso negato o articolo non disponibile.")
            return redirect('catalogo:articolo_detail', pk=offerta.articolo.pk)
        
        azione = request.POST.get('azione')
        if azione == 'accettata':
            # se esiste già un'offerta accettata per lo stesso articolo, redirecta l'utente alla pagina dell'articolo senza accettare l'offerta
            if Offerta.objects.filter(articolo=offerta.articolo, stato='accettata').exists():
                messages.warning(request, "Esiste già un'offerta accettata per questo articolo.")
                return redirect('catalogo:articolo_detail', pk=offerta.articolo.pk)

            #accetta l'offerta e setta tutte le altre a "rifiutata"
            offerta.stato = 'accettata'
            Offerta.objects.filter(articolo=offerta.articolo, stato='in_attesa').exclude(pk=offerta.pk).update(stato='rifiutata') 

            
        if azione == 'rifiutata':
            offerta.stato = 'rifiutata'
            
        if azione == 'controfferta':
            offerta.prezzo_offerta = request.POST.get('prezzo_controfferta')
            offerta.stato = 'controfferta'
            
        if azione == 'annullata': #se l'acquirente annulla l'offerta
            offerta.stato = 'annullata'
            
        offerta.save()

        crea_messaggio_sistema(offerta.articolo, offerta.acquirente, 
                               f"Offerta di {offerta.prezzo_offerta}€ {offerta.get_stato_display().lower()} dal venditore.")
        invia_notifica(
            offerta.acquirente.user.id,
            f"La tua offerta di {offerta.prezzo_offerta}€ per '{offerta.articolo.titolo}' è stata {offerta.get_stato_display()}.",
            url=reverse_lazy('catalogo:articolo_detail', kwargs={'pk': offerta.articolo.pk})
        )

        # cosi quando clicco accetta/rifiuta da /trasizioni/offerte rimani nella stessa pagina
        next_url = request.POST.get('next')
        if next_url:
            return redirect(next_url)
        return redirect('catalogo:articolo_detail', pk=offerta.articolo.pk)



@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists())
def gestione_offerte(request):
    """Visualizza le offerte ricevute e inviate dall'utente loggato."""
    profilo = request.user.profilo
    offerte_ricevute = Offerta.objects.filter(articolo__venditore=profilo).select_related('articolo', 'acquirente__user').order_by('-pk')
    offerte_inviate =  Offerta.objects.filter(acquirente= profilo).select_related('articolo', 'articolo__venditore__user').order_by('-pk')
    return render(request, 'transizioni/offerte.html', {'offerte_ricevute' : offerte_ricevute,
                                                        'offerte_inviate' : offerte_inviate})