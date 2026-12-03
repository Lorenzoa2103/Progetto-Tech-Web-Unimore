from decimal import Decimal, InvalidOperation

from django.shortcuts import  redirect, render
from django.db.models import Avg, Count
from django.contrib import messages
from django.contrib.auth import login, logout, get_user_model
from django.contrib.auth.decorators import user_passes_test, login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import Group
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, UpdateView

from transizioni.models import RichiestaReso
from .forms import ProfiloForm, RegistrazioneForm
from .models import Profilo
"""
CRUD METHODS (django.views.generic)
- CreateView: per creare un nuovo oggetto                       (C)
- ListView: per visualizzare una lista di oggetti               (R) 
- DetailView: per visualizzare i dettagli di un singolo oggetto (R)
- UpdateView: per aggiornare i dettagli di un singolo oggetto   (U)
- DeleteView: per eliminare un singolo oggetto                  (D)
"""

class RegisterView(CreateView):
    """
    View per la registrazione di un nuovo utente. Utilizza il form di registrazione personalizzato (RegistrazioneForm) e, 
    una volta che l'utente è stato creato con successo, crea anche un profilo associato a quell'utente. 
    Inoltre, aggiunge l'utente al gruppo "Registrati" e lo logga automaticamente.
    """
    form_class = RegistrazioneForm
    template_name = 'registration/register.html'
    success_url = reverse_lazy('utenti:profilo')

    def form_valid(self, form):
        response = super().form_valid(form)
        Profilo.objects.create(user=self.object)
        gruppo, _ = Group.objects.get_or_create(name='Registrati') # "_" è un placeholder per il secondo valore restituito da get_or_create, ovvero può essere ignorato se non necessario
        self.object.groups.add(gruppo)
        login(self.request, self.object)

        messages.success(self.request, "Registrazione completata! Benvenuto.") #messaggio di successo del form di registrazione
        return response


class VetrinaUtenteView(DetailView):
    """
    View per visualizzare la vetrina di un utente. Utilizza il modello Profilo e il template 'utenti/vetrina.html'.
    """
    model = Profilo
    template_name = 'utenti/vetrina.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['articoli_in_vendita'] = self.object.articoli.filter(stato_annuncio= 'Disponibile').prefetch_related('immagini_articolo')
        stats = self.object.recensioni_destinatario.aggregate(media=Avg('voto'), totale=Count('id'))
        context['media_voti'] = stats['media'] if stats['media'] is not None else 0
        context['totale_recensioni'] = stats['totale']
        if self.request.user.is_authenticated:
            context['recensioni'] = self.object.recensioni_destinatario.select_related('autore__user')
        return context


class ProfiloDetailView(LoginRequiredMixin, DetailView):
    """
    View per visualizzare i dettagli del profilo dell'utente loggato. Utilizza il modello Profilo e il template 'utenti/profilo.html'.
    Il metodo get_object è sovrascritto per restituire il profilo dell'utente loggato, evitando così la necessità di passare un pk nell'URL.
    """
    model = Profilo
    template_name = 'utenti/profilo.html'
    

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['articoli_in_vendita'] = self.object.articoli.filter(stato_annuncio= 'Disponibile').prefetch_related('immagini_articolo')
        context['acquisti'] = self.object.transazioni.all()
        context['vendite'] = self.object.transazioni_venditore.all()

        stats = self.object.recensioni_destinatario.aggregate(media=Avg('voto'), totale=Count('id'))
        context['media_voti'] = stats['media'] if stats['media'] is not None else 0
        context['totale_recensioni'] = stats['totale']
        context['recensioni'] = self.object.recensioni_destinatario.select_related('autore__user')
        context['transazioni_recensite'] = set(
            self.object.recensioni_autore.values_list('transazione_id', flat=True)
        )
        context['is_staff_group'] = self.request.user.groups.filter(name='Staff').exists()
        return context

    def get_object(self):
        return self.request.user.profilo

    def dispatch(self, request, *args, **kwargs):
        """dispatch: usato per controllare se l'utente loggato ha un profilo associato. 
        Se non ce l'ha (admin /staff), viene reindirizzato alla pagina di login con un messaggio di avviso."""
        if request.user.is_authenticated and not hasattr(request.user, 'profilo'):
            messages.warning(request, "Admin non ha questa funzione, loggati con un altro account.")
            return redirect('login')
        return super().dispatch(request, *args, **kwargs)



class ProfiloUpdateView(LoginRequiredMixin, UpdateView):
    form_class = ProfiloForm
    template_name = 'utenti/profilo_update.html'
    success_url = reverse_lazy('utenti:profilo')

    #override del metodo get_object per ottenere il profilo dell'utente loggato e updatare solo quello, senza quindi bisogno di passare pk nell URL
    def get_object(self):
        return self.request.user.profilo

    # messaggio di successo del form di aggiornamento profilo
    def form_valid(self, form):
        messages.success(self.request, "Profilo aggiornato con successo.")
        return super().form_valid(form)

    def dispatch(self, request, *args, **kwargs):
        """dispatch: usato per controllare se l'utente loggato ha un profilo associato. 
        Se non ce l'ha (admin /staff), viene reindirizzato alla pagina di login con un messaggio di avviso."""
        if request.user.is_authenticated and not hasattr(request.user, 'profilo'):
            messages.warning(request, "Admin non ha questa funzione, loggati con un altro account.")
            return redirect('login')
        return super().dispatch(request, *args, **kwargs)


class ProfiloDeleteView(LoginRequiredMixin, DeleteView):
    model = get_user_model() # funzione che espone auth.User, il modello utente di Django
    success_url = reverse_lazy('utenti:logout')  # Redirige alla home page dopo la cancellazione
    def get_object(self):
        return self.request.user
    


def user_logout(request):

    logout(request)
    return render(request, 'registration/logged_out.html')  # Redirige a una pagina di logout o alla home page


@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists(), login_url=reverse_lazy('utenti:profilo'))
def portafoglio(request):
    """
    View per aggiungere credito (se POST) o visualizzare il portafoglio dell'utente (se GET).
    """
    if request.method == 'POST':
        try:
            importo = Decimal(request.POST.get('importo', '0.00')) #legge importo (convertito da str a decimale) oppure 0.00 se non presente
        except InvalidOperation:
            importo = Decimal('0')
        if importo > 0:
            request.user.profilo.credito += importo
            request.user.profilo.save()
            messages.success(request, f"Hai ricaricato {importo} € nel portafoglio.") # messaggio di successo del form di ricarica portafoglio
        else:
            messages.error(request, "Inserisci un importo valido maggiore di 0.")
        return redirect('utenti:portafoglio')

    if request.method == 'GET':
        profilo = request.user.profilo
        #passa al template il profilo, le transazioni come acquirente e venditore, e le richieste di reso associate alle transazioni dell'utente
        return render(request, 'utenti/portafoglio.html', {'profilo': profilo , 
                                                           'acquisti': profilo.transazioni.select_related('articolo').order_by('-data_ora_transazione'),
                                                           'vendite': profilo.transazioni_venditore.select_related('articolo').order_by('-data_ora_transazione'),
                                                           'resi': RichiestaReso.objects.filter(transazione__acquirente=profilo).select_related('transazione__articolo'),})