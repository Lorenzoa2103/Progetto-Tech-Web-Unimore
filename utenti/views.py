
from django.shortcuts import  render

from django.contrib.auth import login, logout, get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import Group
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, UpdateView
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
    form_class = RegistrazioneForm
    template_name = 'registration/register.html'
    success_url = reverse_lazy('utenti:profilo')

    def form_valid(self, form):
        response = super().form_valid(form)
        Profilo.objects.create(user=self.object)
        gruppo, _ = Group.objects.get_or_create(name='Registrati') # "_" è un placeholder per il secondo valore restituito da get_or_create, ovvero può essere ignorato se non necessario
        self.object.groups.add(gruppo)
        login(self.request, self.object)
        return response



class ProfiloDetailView(LoginRequiredMixin, DetailView):
    model = Profilo
    template_name = 'utenti/profilo.html'

    def get_object(self):
        return self.request.user.profilo




class ProfiloUpdateView(LoginRequiredMixin, UpdateView):
    form_class = ProfiloForm
    template_name = 'utenti/profilo_update.html'
    success_url = reverse_lazy('utenti:profilo')

    #override del metodo get_object per ottenere il profilo dell'utente loggato e updatare solo quello, senza quindi bisogno di passare pk nell URL
    def get_object(self):
        return self.request.user.profilo



class ProfiloDeleteView(LoginRequiredMixin, DeleteView):
    model = get_user_model() # funzione che espone auth.User, il modello utente di Django
    success_url = reverse_lazy('utenti:logout')  # Redirige alla home page dopo la cancellazione
    def get_object(self):
        return self.request.user
    


def user_logout(request):
    logout(request)
    return render(request, 'registration/logged_out.html')  # Redirige a una pagina di logout o alla home page