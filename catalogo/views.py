from urllib import response

from django.shortcuts import redirect, render
from django.db.models import Avg, Q
from django.urls import reverse, reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, DetailView
from django.views.generic.edit import CreateView, UpdateView, DeleteView


from catalogo.forms import ArticoloForm, RicercaArticoliForm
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
    success_url = reverse_lazy('catalogo:articolo_list')  

    def form_valid(self, form):
        immagini = self.request.FILES.getlist('immagini')
        if not immagini:
            form.add_error(None, "Carica almeno un'immagine.")
            return self.form_invalid(form)

        form.instance.venditore = self.request.user.profilo
        response = super().form_valid(form)
        for img in immagini[:5]:
            immaginiArticolo.objects.create(articolo=self.object, immagine=img)
        return response


class ArticoloDetailView(DetailView):
    model= Articolo
    template_name = 'catalogo/articolo.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["immagini"] = self.object.immagini_articolo.all()
        context["media_venditore"] = self.object.venditore.recensioni_destinatario.aggregate(Avg('voto'))['voto__avg']
        return context
    
    
    
class ArticoloUpdateView(LoginRequiredMixin, GroupRequiredMixin, UpdateView):
    group_required = 'Registrati'
    model = Articolo
    form_class = ArticoloForm
    template_name = "catalogo/articolo_create.html"

    def get_queryset(self):
        return Articolo.objects.filter(venditore=self.request.user.profilo) #solo il proprietario può modificare

    def form_valid(self, form):
        response = super().form_valid(form)
        rimanenti = max(0, 5 - self.object.immagini_articolo.count())
        for img in self.request.FILES.getlist('immagini')[:rimanenti]:
            immaginiArticolo.objects.create(articolo=self.object, immagine=img)
        return response

    def get_success_url(self):
        return reverse('catalogo:articolo_detail', kwargs={'pk': self.object.pk})


class ArticoloDeleteView(LoginRequiredMixin, GroupRequiredMixin, DeleteView):
    model = Articolo
    template_name = 'catalogo/articolo_delete_confirm.html'
    success_url = reverse_lazy('catalogo:articolo_list')

    def get_queryset(self):
        return Articolo.objects.filter(venditore=self.request.user.profilo)

class ArticoloListView(ListView):
    model = Articolo
    template_name = 'catalogo/articolo_list.html'
    context_object_name = 'articoli'

    #setter per il numero di articoli per pagina (input user:)
    def get_paginate_by(self, queryset):
        return int(self.request.GET.get('paginate_by', 10))


    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = RicercaArticoliForm(self.request.GET or None)
        return context

    def get_queryset(self):


        # __ = rappresenta una relazione
        qs = (
            Articolo.objects.filter(stato_annuncio='Disponibile')
            .select_related('venditore__user', 'categoria')
            .prefetch_related('immagini_articolo')
            .annotate(media_venditore=Avg('venditore__recensioni_destinatario__voto'))
        )

        form = RicercaArticoliForm(self.request.GET or None)
        if form.is_valid():
            data = form.cleaned_data
            if data.get('q'):
                q = data['q']
                qs = qs.filter(
                    Q(titolo__icontains=q) | Q(descrizione__icontains=q) | Q(marca__icontains=q)
                )
            if data.get('categoria'):
                qs = qs.filter(categoria=data['categoria'])
            if data.get('marca'):
                qs = qs.filter(marca__icontains=data['marca'])
            if data.get('taglia'):
                qs = qs.filter(taglia__icontains=data['taglia'])
            if data.get('stato_usura'):
                qs = qs.filter(stato_usura=data['stato_usura'])
            if data.get('prezzo_min') is not None:
                qs = qs.filter(prezzo__gte=data['prezzo_min'])
            if data.get('prezzo_max') is not None:
                qs = qs.filter(prezzo__lte=data['prezzo_max'])

            mappa_ordine = {
                'prezzo_asc': 'prezzo',
                'prezzo_desc': '-prezzo',
                'data_pubblicazione_desc': '-data_pubblicazione',
                'data_pubblicazione_asc': 'data_pubblicazione',
                'media_venditore': '-media_venditore',
            }
            ordine = mappa_ordine.get(data.get('ordine'), '-data_pubblicazione')
            return qs.order_by(ordine)

        return qs.order_by('-data_pubblicazione')


