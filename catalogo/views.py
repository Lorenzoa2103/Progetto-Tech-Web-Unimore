from urllib import response

from django.shortcuts import redirect, render

from django.urls import reverse, reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic.edit import CreateView

from catalogo.forms import ArticoloForm
from catalogo.models import Articolo, immaginiArticolo



class GroupRequiredMixin(UserPassesTestMixin):
    group_required = 'Registrati'  # Nome del gruppo richiesto

    def test_func(self):
        return self.request.user.groups.filter(name=self.group_required).exists()

    def handle_no_permission(self):
        return redirect(f"{reverse('login')}?auth=notok")


class ArticoloCreateView(LoginRequiredMixin, GroupRequiredMixin, CreateView):
    group_required = 'Registrati'  # Nome del gruppo richiesto
    model = Articolo
    form_class = ArticoloForm
    template_name = 'catalogo/articolo_create.html'
    success_url = reverse_lazy('utenti:profilo')  

    def form_valid(self, form):
        form.instance.venditore = self.request.user.profilo
        response = super().form_valid(form)  # qui crea self.object (l'Articolo nel DB)
        immaginiArticolo.objects.create(
            articolo=self.object,
            immagine=form.cleaned_data['immagine']
        )
        return response