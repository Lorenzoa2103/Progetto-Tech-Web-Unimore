from datetime import timedelta

from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView
from django.contrib.auth.mixins import LoginRequiredMixin

from catalogo.models import Articolo
from catalogo.views import GroupRequiredMixin
from transizioni.models import Offerta, Recensione, RichiestaReso, Transazione, Pacco
from .forms import OffertaForm, RecensioneForm, RichiestaResoForm

@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists()) #funziona lambda: ritorna u come utente filtrato
def invia_offerta(request, articolo_pk):
    articolo = get_object_or_404(Articolo, pk=articolo_pk)
    if request.method == 'POST':
        if articolo.stato_annuncio != 'Disponibile' or request.user.profilo == articolo.venditore:
            raise RuntimeError("RunTimeError: articolo non disponibile o acquirente == venditore")

        form = OffertaForm(articolo, request.POST)
        if form.is_valid():
            Offerta.objects.create( #crea l'entry nel db
                articolo=articolo,
                acquirente=request.user.profilo,
                prezzo_offerta=form.cleaned_data['prezzo_offerta'],
            )
        return redirect('catalogo:articolo_detail', pk=articolo.pk)
    else:
        raise ValueError("Metodo non consentito. Utilizzare POST per inviare un'offerta.")



@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists())
def gestisci_offerta(request, offerta_pk):
    offerta = get_object_or_404(Offerta, pk=offerta_pk)
    if request.method == 'POST':
        if offerta.articolo.venditore != request.user.profilo or offerta.articolo.stato_annuncio != 'Disponibile':
            raise RuntimeError("RunTimeError: articolo non disponibile o acquirente == venditore")

        azione = request.POST.get('azione')
        if azione == 'accettata':
            offerta.stato = 'accettata' 
            
        if azione == 'rifiutata':
            offerta.stato = 'rifiutata'
            
        if azione == 'controfferta':
            offerta.prezzo_offerta = request.POST.get('prezzo_controfferta')
            offerta.stato = 'controfferta'
            
        if azione == 'annullata': #se l'acquirente annulla l'offerta
            offerta.stato = 'annullata'
            
        offerta.save()
        return redirect('catalogo:articolo_detail', pk=offerta.articolo.pk)



@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists())
def acquista_articolo(request, articolo_pk):
    articolo = get_object_or_404(Articolo, pk=articolo_pk)
    if articolo.stato_annuncio != 'Disponibile' or articolo.venditore == request.user.profilo:
        raise RuntimeError("RunTimeError: articolo non disponibile o acquirente == venditore") 

    offerta_accettata = Offerta.objects.filter(articolo = articolo, acquirente = request.user.profilo, stato='accettata').first()
    if(offerta_accettata):
        prezzo_finale=offerta_accettata.prezzo_offerta 
    else: prezzo_finale=articolo.prezzo

    Transazione.objects.create(articolo=articolo,
                                acquirente=request.user.profilo,
                                  venditore=articolo.venditore,
                                    prezzo_finale=prezzo_finale,
                                      stato='approvato')

    articolo.stato_annuncio = 'Venduto'
    articolo.save()
    return redirect('utenti:profilo')



@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists())
def conferma_spedizione(request, transazione_pk):
    transazione = get_object_or_404(Transazione, pk=transazione_pk)

    if transazione.venditore != request.user.profilo or transazione.stato != 'approvato':
        raise RuntimeError("RunTimeError: transazione != approvata o accesso negato ") 

    cod = request.POST.get('codice_tracciamento')
    peso = request.POST.get('peso')

    Pacco.objects.create(
        transazione=transazione,
        peso=peso
    )
    transazione.codice_tracciamento=cod
    transazione.stato='spedito'
    transazione.save()

    return redirect('utenti:profilo')



@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists())
def conferma_ricezione(request, transazione_pk):
    transazione = get_object_or_404(Transazione, pk=transazione_pk)

    if transazione.acquirente != request.user.profilo or transazione.stato != 'spedito':
        raise RuntimeError("RunTimeError: transazione != spedita o accesso negato ") 

    transazione.stato = 'ricevuto'
    transazione.data_ora_ricezione = timezone.now()
    transazione.save()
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
                raise RuntimeError("RunTimeError: accesso negato. L'utente non è coinvolto nella transazione.")

            #se è gia stata lasciata una recensione, non si può lasciare un'altra recensione
            if Recensione.objects.filter(transazione=transazione, autore=self.request.user.profilo).exists():
                raise RuntimeError("RunTimeError: recensione già lasciata. Non è possibile lasciare un'altra recensione.")
        


            #se l'utente è l'acquirente, allora l'autore della recensione è l'acquirente e il destinatario è il venditore, altrimenti viceversa
            if self.request.user.profilo == transazione.acquirente:
                form.instance.autore = transazione.acquirente
                form.instance.destinatario = transazione.venditore
            else:
                form.instance.autore = transazione.venditore
                form.instance.destinatario = transazione.acquirente

            form.instance.transazione = transazione
        else:
            raise RuntimeError("RunTimeError: la transazione non è stata completata. Non è possibile lasciare una recensione.")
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
            and timezone.now() <= transazione.data_ora_ricezione + timedelta(days=14)):

            form.instance.transazione = transazione
            pacco = getattr(transazione, 'pacco', None)
            if pacco:
                form.instance.pacco = pacco
            else:
                raise RuntimeError("RunTimeError: non è possibile richiedere il reso. Nessun pacco associato alla transazione.")
        else: raise RuntimeError("RunTimeError: non è possibile richiedere il reso in questo momento.")

        return super().form_valid(form)
   