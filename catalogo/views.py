from django.shortcuts import redirect
from django.db.models import Avg, Q

from django.urls import reverse, reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, DetailView
from django.views.generic.edit import CreateView, UpdateView, DeleteView
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages

from catalogo.forms import ArticoloForm, RicercaArticoliForm
from catalogo.models import Articolo, immaginiArticolo, Categoria
from transizioni.models import Offerta
from chat.consumers import invia_notifica


class GroupRequiredMixin(UserPassesTestMixin):
    group_required = 'Registrati'  # Nome del gruppo richiesto, Registrati è default (posso overridearlo nelle classi figlie)

    def test_func(self):
        return self.request.user.groups.filter(name=self.group_required).exists()

    def handle_no_permission(self):
        return redirect(f"{reverse('login')}?auth=notok")


def get_categorie_config():
    """
    Funzione per ottenere la configurazione delle categorie, indicando se hanno marca e taglia.
    """
    return {
        str(c.pk): {'ha_marca': c.ha_marca, 'ha_taglia': c.ha_taglia}
        for c in Categoria.objects.all()
    }


@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists())
def toggle_preferito(request, pk):
    if request.method != 'POST':
            return JsonResponse({'error': 'Metodo non consentito'}, status=405)
    
    articolo = get_object_or_404(Articolo, pk=pk)
    if request.user.profilo in articolo.preferiti.all():
        articolo.preferiti.remove(request.user.profilo)
        is_preferito = False
    else:
        articolo.preferiti.add(request.user.profilo)
        is_preferito = True
    
    return JsonResponse({'is_preferito': is_preferito, 'totale': articolo.preferiti.count()})


class PreferitiListView(LoginRequiredMixin, GroupRequiredMixin, ListView):
    template_name = 'catalogo/preferiti_list.html'
    context_object_name = 'articoli'
    def get_queryset(self):
        # queryset per ottenere gli articoli preferiti dell'utente loggato, filtrando solo quelli disponibili e prefetchando le immagini associate
        return self.request.user.profilo.preferiti.filter(stato_annuncio='Disponibile').prefetch_related('immagini_articolo')



def autocomplete_articoli(request):
    q = request.GET.get('q', '').strip()
    if len(q) < 2: #se digitate meno di 2 caratteri, non faccio la query
        return JsonResponse({'risultati': []})
    articoli = Articolo.objects.filter(stato_annuncio='Disponibile').filter(
        Q(titolo__icontains=q) | Q(marca__icontains=q))[:5]  # limito a 5 risultati
    return JsonResponse({'risultati': [{'id': a.pk, 'titolo': a.titolo, 'prezzo': str(a.prezzo), 
                                        'url': reverse('catalogo:articolo_detail', kwargs={'pk': a.pk})} for a in articoli]})





class ArticoloCreateView(LoginRequiredMixin, GroupRequiredMixin, CreateView):
    group_required = 'Registrati'  # Nome del gruppo richiesto
    model = Articolo
    form_class = ArticoloForm
    template_name = 'catalogo/articolo_create.html'
    success_url = reverse_lazy('catalogo:articoli_utente')  

    def form_valid(self, form):
        immagini = self.request.FILES.getlist('immagini')
        if not immagini:
            form.add_error(None, "Carica almeno un'immagine.")
            return self.form_invalid(form)

        form.instance.venditore = self.request.user.profilo
        response = super().form_valid(form)
        for img in immagini[:5]:
            immaginiArticolo.objects.create(articolo=self.object, immagine=img)

        messages.success(self.request, "Articolo pubblicato con successo!") #messaggio di successo del form di creazione articolo
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categorie_config'] = get_categorie_config()
        return context


class ArticoloDetailView(DetailView):
    model= Articolo
    template_name = 'catalogo/articolo.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["immagini"] = self.object.immagini_articolo.all()
        context["media_venditore"] = self.object.venditore.recensioni_destinatario.aggregate(Avg('voto'))['voto__avg']

        # verifico se esiste un'offerta accettata per l'articolo da parte dell'utente loggato. Se esiste, aggiungo questa informazione al contesto. per aggiornare il prezzo
        if self.request.user.is_authenticated and hasattr(self.request.user, 'profilo'):
            context["offerta_accettata"] = Offerta.objects.filter(
                articolo=self.object,
                acquirente=self.request.user.profilo,
                stato='accettata'
            ).first()
        return context
    
    
    
class ArticoloUpdateView(LoginRequiredMixin, GroupRequiredMixin, UpdateView):
    group_required = 'Registrati'
    model = Articolo
    form_class = ArticoloForm
    template_name = "catalogo/articolo_create.html"

    def get_queryset(self):
        return Articolo.objects.filter(venditore=self.request.user.profilo) #solo il proprietario può modificare

    
    def form_valid(self, form):
        vecchio_prezzo = self.get_object().prezzo
        response = super().form_valid(form)
        rimanenti = max(0, 5 - self.object.immagini_articolo.count())
        for img in self.request.FILES.getlist('immagini')[:rimanenti]:
            immaginiArticolo.objects.create(articolo=self.object, immagine=img)

        if self.object.prezzo != vecchio_prezzo:
            # Logica per notificare gli utenti che hanno messo l'articolo nei preferiti
            for profilo in self.object.preferiti.all():
                invia_notifica(user_id=profilo.user.id, 
                               testo=f"Il prezzo dell'articolo '{self.object.titolo}' è cambiato da {vecchio_prezzo}€ a {self.object.prezzo}€.",
                               url=reverse('catalogo:articolo_detail', kwargs={'pk': self.object.pk}))

        messages.success(self.request, "Articolo aggiornato con successo!") #messaggio di successo del form di aggiornamento articolo
        return response

        
    def get_success_url(self):
        return reverse('catalogo:articolo_detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categorie_config'] = get_categorie_config()
        return context


class ArticoloDeleteView(LoginRequiredMixin, GroupRequiredMixin, DeleteView):
    model = Articolo
    template_name = 'catalogo/articolo_delete_confirm.html'
    success_url = reverse_lazy('catalogo:articoli_utente')  

    def get_queryset(self):
        return Articolo.objects.filter(venditore=self.request.user.profilo)

    # messaggio di successo del form di eliminazione articolo
    def form_valid(self, form):
        messages.success(self.request, "Articolo eliminato.")
        return super().form_valid(form)



class ArticoloListUtenteView(LoginRequiredMixin, GroupRequiredMixin, ListView):
    model = Articolo
    template_name = 'catalogo/articolo_list.html'
    context_object_name = 'articoli'

    def get_queryset(self):
        return Articolo.objects.filter(venditore=self.request.user.profilo).prefetch_related('immagini_articolo').order_by('-data_pubblicazione')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['solo_miei'] = True
        return context
    
    



class ArticoloListView(ListView):
    model = Articolo
    template_name = 'catalogo/articolo_list.html'
    context_object_name = 'articoli'

    #setter per il numero di articoli per pagina (input user:)
    def get_paginate_by(self, queryset):
        try:
            val = int(self.request.GET.get('paginate_by', 10))
            return val if val > 0 else 10
        except (TypeError, ValueError): # se l'input non è un numero valido, ritorno il default
            return 10


    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = RicercaArticoliForm(self.request.GET or None)
        context['categorie_config'] = get_categorie_config()
        # se l'utente è autenticato e ha un profilo, creo una mappa delle offerte accettate per gli articoli visualizzati e 
        # aggiungo il prezzo scontato al contesto
        if self.request.user.is_authenticated and hasattr(self.request.user, 'profilo'):
            offerte_map = dict(
                Offerta.objects.filter(
                    acquirente=self.request.user.profilo,
                    stato='accettata'
                ).values_list('articolo_id', 'prezzo_offerta')
            )
            for art in context['object_list']:
                art.prezzo_scontato = offerte_map.get(art.pk)
            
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


