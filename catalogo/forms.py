from django import forms
from .models import Articolo, Categoria
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit
"""
forms.ModelForm vs forms.Form:
- ModelForm passa un modello, quindi è un form dedito a operazioni CRUD su un modello
- Form è piu generico, non legato a un modello (es ricerca/filtri)
"""


class ArticoloForm(forms.ModelForm):
    class Meta:
        model = Articolo
        fields = ['titolo', 'categoria', 'descrizione', 'marca', 'taglia', 'stato_usura', 'prezzo']

    #per evitare che l'utente inserisca un DecimalField senza vincolo <= 0 
    def clean_prezzo(self):
        prezzo = self.cleaned_data.get('prezzo')
        if prezzo is None or prezzo <= 0:
            raise forms.ValidationError("Il prezzo deve essere maggiore di zero.")
        return prezzo


class RicercaArticoliForm(forms.Form):
    q = forms.CharField(label='Cerca', max_length=100, required=False)

    #carica le categorie già presenti nel DB.
    categoria = forms.ModelChoiceField(queryset=Categoria.objects.all(), label='Categoria', required=False, empty_label='Tutte le categorie')

    #carica le marche e taglie già presenti nel DB
    marca = forms.CharField(label='Marca', required=False)
    taglia = forms.CharField(label='Taglia', required=False)  
    
    stato_usura = forms.ChoiceField(label='Stato di usura', choices=[('', 'Tutti gli stati')] + Articolo.STATO_USURA_CHOICES, required=False)
    
    prezzo_min = forms.DecimalField(label='Prezzo minimo', required=False, min_value=0) #convert to slidebar
    prezzo_max = forms.DecimalField(label='Prezzo massimo', required=False, min_value=0)

    
    ordine = forms.ChoiceField(label='Ordina per', choices=[('prezzo_asc', 'Prezzo (dal più basso)'), ('prezzo_desc', 'Prezzo (dal più alto)'), ('data_pubblicazione_desc', 'Data di pubblicazione (più recente)'), ('data_pubblicazione_asc', 'Data di pubblicazione (più vecchia)'), ('media_venditore', 'Valutazione  del venditore')], required=False)
